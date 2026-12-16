"""Business logic service for PDF RAG ingestion, retrieval, and chat history using Pinecone."""

import asyncio
import logging
from pathlib import Path
from typing import Any, Optional
from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ai.embeddings import embed_documents_batched, embed_query
from app.ai.llm import invoke_text_chain, is_groq_configured
from app.ai.prompts.rag_prompts import RAG_ANSWER_PROMPT
from app.ai.vector_store import (
    delete_document_vectors,
    search_similar_chunks,
    upsert_chunk_vectors,
)
from app.core.config import settings
from app.repositories.document_repository import document_repository
from app.schemas.rag_schema import AskQuestionRequest
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc
from app.utils.pdf_utils import extract_pdf_pages_sync, validate_and_save_pdf

logger = logging.getLogger("studynest.rag_service")


def create_document_chunks(
    *,
    pages: list[dict[str, Any]],
    document_id: str,
    document_name: str,
    filename: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Split PDF pages into overlapping chunks with metadata using LangChain Text Splitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks: list[dict[str, Any]] = []
    chunk_global_index = 0

    for page in pages:
        page_text = (page.get("text") or "").strip()
        if not page_text:
            continue

        page_splits = splitter.split_text(page_text)
        for split in page_splits:
            chunk_text = split.strip()
            if not chunk_text:
                continue

            chunk_id = f"{document_id}_{chunk_global_index}"
            all_chunks.append(
                {
                    "id": chunk_id,
                    "chunkIndex": chunk_global_index,
                    "text": chunk_text,
                    "metadata": {
                        "userId": str(user_id),
                        "documentId": str(document_id),
                        "filename": filename,
                        "documentName": document_name,
                        "pageNumber": page["pageNumber"],
                        "chunkIndex": chunk_global_index,
                        "chunkId": chunk_id,
                    },
                }
            )
            chunk_global_index += 1

    return all_chunks


async def upload_and_schedule_indexing(
    *,
    user_id: str,
    file: UploadFile,
    title: Optional[str] = None,
) -> tuple[dict[str, Any], str]:
    """Validate/save uploaded PDF, create Document record, and return (serialized_doc, doc_id)."""
    saved = await validate_and_save_pdf(file)
    resolved_title = (title or "").strip() or Path(saved["originalName"]).stem

    doc = await document_repository.create_document(
        title=resolved_title,
        original_name=saved["originalName"],
        file_path=saved["filePath"],
        file_size=saved["fileSize"],
        mime_type=saved["mimeType"],
        user_id=user_id,
        collection_name=settings.PINECONE_INDEX_NAME,
    )
    doc_id = str(doc["_id"])
    return serialize_doc(doc), doc_id


async def process_and_index_pdf(document_id: str, user_id: str) -> dict[str, Any]:
    """Extract PDF text with PyMuPDF, chunk via LangChain, embed via Gemini Embeddings API, and upsert into Pinecone."""
    doc = await document_repository.find_document_by_id_and_user(document_id, user_id)
    if not doc:
        raise ApiError(404, "Document record not found.")

    await document_repository.update_document_status(
        document_id, user_id, status="processing", error_message=None
    )

    try:
        # 1. Extract text & pages with PyMuPDF in threadpool
        extracted = await asyncio.to_thread(extract_pdf_pages_sync, doc["filePath"])
        pages = extracted["pages"]
        total_pages = extracted["totalPages"]

        # 2. Split text with LangChain RecursiveCharacterTextSplitter
        chunks = create_document_chunks(
            pages=pages,
            document_id=document_id,
            document_name=doc["title"],
            filename=doc.get("originalName") or doc["title"],
            user_id=user_id,
        )
        if not chunks:
            raise ApiError(400, "No readable text chunks could be produced from this PDF.")

        # 3. Generate Gemini Embeddings (gemini-embedding-001, 768 dims, RETRIEVAL_DOCUMENT)
        vectors = await embed_documents_batched([c["text"] for c in chunks])
        chunks_with_vectors = [
            {**chunk, "vector": vector} for chunk, vector in zip(chunks, vectors)
        ]

        # 4. Clean stale vectors on retry & upsert into Pinecone
        index_name = settings.PINECONE_INDEX_NAME
        previous_chunks = int(doc.get("chunkCount") or 0)
        if previous_chunks > len(chunks_with_vectors):
            await delete_document_vectors(
                document_id,
                user_id,
                index_name=index_name,
                chunk_count=previous_chunks,
            )

        await upsert_chunk_vectors(chunks_with_vectors, index_name=index_name)

        # 5. Mark document indexed
        updated = await document_repository.update_document_status(
            document_id,
            user_id,
            status="indexed",
            total_pages=total_pages,
            chunk_count=len(chunks),
            error_message=None,
            collection_name=index_name,
        )
        return serialize_doc(updated)
    except Exception as exc:
        logger.error("[RAG Indexing Failed for %s]: %s", document_id, exc)
        await document_repository.update_document_status(
            document_id,
            user_id,
            status="failed",
            error_message=str(exc),
        )
        raise


async def run_background_indexing(document_id: str, user_id: str) -> None:
    """Background task wrapper catching exceptions so upload request never crashes."""
    try:
        await process_and_index_pdf(document_id, user_id)
    except Exception as exc:
        logger.error("Background indexing failed for doc %s: %s", document_id, exc)


async def get_documents(user_id: str) -> list[dict[str, Any]]:
    """List user's uploaded PDF documents."""
    docs = await document_repository.find_documents_by_user(user_id)
    return serialize_doc(docs)


async def get_document_by_id(document_id: str, user_id: str) -> dict[str, Any]:
    """Fetch a single document owned by user."""
    doc = await document_repository.find_document_by_id_and_user(document_id, user_id)
    if not doc:
        raise ApiError(404, "Document not found.")
    return serialize_doc(doc)


async def delete_document(document_id: str, user_id: str) -> bool:
    """Delete Pinecone vectors, local file, and MongoDB Document record."""
    doc = await document_repository.find_document_by_id_and_user(document_id, user_id)
    if not doc:
        raise ApiError(404, "Document not found.")

    index_name = settings.PINECONE_INDEX_NAME
    await delete_document_vectors(
        document_id,
        user_id,
        index_name=index_name,
        chunk_count=int(doc.get("chunkCount") or 0),
    )

    file_path = doc.get("filePath")
    if file_path:
        path = Path(file_path)
        if path.exists():
            try:
                path.unlink()
            except OSError as exc:
                logger.warning("Failed to remove file %s: %s", file_path, exc)

    await document_repository.delete_document(document_id, user_id)
    return True


async def ask_document_question(
    user_id: str,
    payload: AskQuestionRequest,
) -> dict[str, Any]:
    """Retrieve matching chunks via Gemini Embeddings + Pinecone and synthesize grounded answer via Groq."""
    question = payload.question.strip()
    if not question:
        raise ApiError(400, "Question cannot be empty.")

    target_doc_ids = [did for did in payload.documentIds if did] if payload.documentIds else []
    if not target_doc_ids and payload.documentId:
        target_doc_ids = [payload.documentId]

    if target_doc_ids:
        verified_docs = await document_repository.find_documents_by_ids_and_user(
            target_doc_ids, user_id
        )
        if not verified_docs:
            raise ApiError(403, "Unauthorized access or document does not exist.")

    session = None
    if payload.sessionId:
        session = await document_repository.find_session_by_id_and_user(
            payload.sessionId, user_id
        )

    if session is None:
        title = question[:50] + ("..." if len(question) > 50 else "")
        session = await document_repository.create_chat_session(
            title=title,
            user_id=user_id,
            document_ids=target_doc_ids,
        )

    session_id = str(session["_id"])

    # Persist user question
    await document_repository.create_chat_message(
        session_id=session_id,
        user_id=user_id,
        role="user",
        content=question,
    )

    # 1. Embed query with Gemini Embeddings (RETRIEVAL_QUERY) & retrieve top chunks from Pinecone
    query_vector = await embed_query(question)
    retrieved_chunks = await search_similar_chunks(
        query_vector=query_vector,
        user_id=user_id,
        document_ids=target_doc_ids,
        limit=5,
        index_name=settings.PINECONE_INDEX_NAME,
    )

    context_text = "\n\n---\n\n".join(
        f'[Source {idx + 1} | Document: "{chunk["documentName"]}", Page {chunk["pageNumber"]}]:\n{chunk["text"]}'
        for idx, chunk in enumerate(retrieved_chunks)
    )

    sources = [
        {
            "documentId": chunk.get("documentId"),
            "documentName": chunk.get("documentName"),
            "pageNumber": chunk.get("pageNumber"),
            "score": chunk.get("score"),
            "textSnippet": (chunk.get("text") or "")[:160] + "...",
        }
        for chunk in retrieved_chunks
    ]

    # 2. Generate grounded answer using Groq LLM
    if not is_groq_configured():
        answer = (
            "AI configuration is missing or pending. Please set GROQ_API_KEY in backend environment to receive live generated answers."
        )
    else:
        answer = await invoke_text_chain(
            RAG_ANSWER_PROMPT,
            {
                "context_text": context_text or "No direct matching excerpts found in the vector database.",
                "question": question,
            },
            temperature=0.3,
        )

    assistant_msg = await document_repository.create_chat_message(
        session_id=session_id,
        user_id=user_id,
        role="assistant",
        content=answer,
        sources=sources,
    )
    await document_repository.touch_session(session_id)

    return {
        "sessionId": session_id,
        "message": serialize_doc(assistant_msg),
        "sources": sources,
    }


async def get_chat_sessions(user_id: str) -> list[dict[str, Any]]:
    """List RAG chat sessions for user."""
    sessions = await document_repository.find_sessions_by_user(user_id)
    return serialize_doc(sessions)


async def get_session_messages(session_id: str, user_id: str) -> dict[str, Any]:
    """Retrieve a RAG chat session and its full message history."""
    session = await document_repository.find_session_by_id_and_user(session_id, user_id)
    if not session:
        raise ApiError(404, "Chat session not found.")

    messages = await document_repository.find_messages_by_session(session_id)
    return {
        "session": serialize_doc(session),
        "messages": serialize_doc(messages),
    }


async def delete_chat_session(session_id: str, user_id: str) -> bool:
    """Delete a RAG chat session and its messages."""
    deleted = await document_repository.delete_session_and_messages(session_id, user_id)
    if not deleted:
        raise ApiError(404, "Chat session not found.")
    return True
