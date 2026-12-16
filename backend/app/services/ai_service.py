"""Business logic service for AI Study Assistant powered by Groq + LangChain."""

from app.ai.llm import invoke_text_chain
from app.ai.prompts.study_prompts import (
    EXAM_QUESTIONS_PROMPT,
    EXPLAIN_CONCEPT_PROMPT,
    REVISION_NOTES_PROMPT,
    STUDY_CHAT_PROMPT,
    SUMMARIZE_FOLDER_PROMPT,
    SUMMARIZE_NOTE_PROMPT,
)
from app.repositories.folder_repository import folder_repository
from app.repositories.note_repository import note_repository
from app.schemas.ai_schema import (
    ExamQuestionsRequest,
    ExplainConceptRequest,
    RevisionNotesRequest,
    StudyChatRequest,
    SummarizeRequest,
)
from app.utils.exceptions import ApiError

MAX_CONTEXT_CHARS = 24000


def _truncate_text(text: str, max_chars: int = MAX_CONTEXT_CHARS) -> str:
    """Safely truncate oversized study material to stay within model context limits."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n\n[...truncated due to token length limit]"


async def summarize_note(user_id: str, note_id: str, payload: SummarizeRequest) -> str:
    """Summarize a single user-owned note using Groq LLM."""
    note = await note_repository.find_by_id_and_user(note_id, user_id, populate_folder=False)
    if not note:
        raise ApiError(404, "Note not found.")

    content = (note.get("content") or "").strip()
    if not content:
        raise ApiError(400, "Note content is empty. Cannot summarize.")

    return await invoke_text_chain(
        SUMMARIZE_NOTE_PROMPT,
        {
            "style": payload.style or "detailed",
            "title": note.get("title", "Untitled Note"),
            "content": _truncate_text(content),
        },
        temperature=0.3,
    )


async def summarize_folder(user_id: str, folder_id: str, payload: SummarizeRequest) -> str:
    """Synthesize all notes inside a user-owned folder into a unified summary."""
    folder = await folder_repository.find_by_id_and_user(folder_id, user_id)
    if not folder:
        raise ApiError(404, "Folder not found.")

    notes = await note_repository.find_by_folder_and_user(folder_id, user_id)
    if not notes:
        raise ApiError(400, "No notes found inside this folder to summarize.")

    combined = "\n\n---\n\n".join(
        f"### Note {idx + 1}: {n.get('title', 'Untitled')}\n{n.get('content', '')}"
        for idx, n in enumerate(notes)
    )

    return await invoke_text_chain(
        SUMMARIZE_FOLDER_PROMPT,
        {
            "folder_name": folder.get("name", "Study Folder"),
            "style": payload.style or "detailed",
            "combined_content": _truncate_text(combined),
        },
        temperature=0.3,
    )


async def explain_concept(payload: ExplainConceptRequest) -> str:
    """Explain a concept using the Feynman technique."""
    concept = payload.concept.strip()
    if not concept:
        raise ApiError(400, "Please provide the concept you want explained.")

    context = (payload.context or "").strip()
    context_block = f"Additional Context: {_truncate_text(context, 4000)}" if context else ""

    return await invoke_text_chain(
        EXPLAIN_CONCEPT_PROMPT,
        {
            "target_audience": payload.targetAudience or "university student",
            "concept": concept,
            "context_block": context_block,
        },
        temperature=0.5,
    )


async def generate_exam_questions(user_id: str, payload: ExamQuestionsRequest) -> str:
    """Generate exam-oriented questions with model answers and grading criteria."""
    material = ""
    if payload.noteId:
        note = await note_repository.find_by_id_and_user(
            payload.noteId, user_id, populate_folder=False
        )
        if note:
            material = f"Title: {note.get('title', '')}\nContent:\n{note.get('content', '')}"

    topic = (payload.topic or "").strip()
    if not material and not topic:
        raise ApiError(400, "Please provide either a noteId or a specific topic.")

    return await invoke_text_chain(
        EXAM_QUESTIONS_PROMPT,
        {
            "count": payload.count,
            "topic_block": f"Topic: {topic}" if topic else "",
            "material_block": (
                f"Based on this study material:\n{_truncate_text(material)}"
                if material
                else ""
            ),
        },
        temperature=0.4,
    )


async def generate_revision_notes(user_id: str, payload: RevisionNotesRequest) -> str:
    """Generate high-density active-recall revision sheets."""
    material = ""
    if payload.noteId:
        note = await note_repository.find_by_id_and_user(
            payload.noteId, user_id, populate_folder=False
        )
        if note:
            material = f"Title: {note.get('title', '')}\nContent:\n{note.get('content', '')}"

    topic = (payload.topic or "").strip()
    if not material and not topic:
        raise ApiError(400, "Please provide either a note or a topic.")

    return await invoke_text_chain(
        REVISION_NOTES_PROMPT,
        {
            "topic_block": f"Topic: {topic}" if topic else "",
            "material_block": (
                f"Material:\n{_truncate_text(material)}" if material else ""
            ),
        },
        temperature=0.35,
    )


async def general_study_chat(payload: StudyChatRequest) -> str:
    """Conduct a conversational study session using recent chat history."""
    user_query = (payload.userQuery or "").strip()
    if not user_query and not payload.messages:
        raise ApiError(400, "Query cannot be empty.")

    recent_messages = payload.messages[-8:]
    history_lines = [
        f"{'Student' if m.role == 'user' else 'StudyNest AI'}: {m.content}"
        for m in recent_messages
    ]
    formatted_history = _truncate_text("\n".join(history_lines), 16000)

    return await invoke_text_chain(
        STUDY_CHAT_PROMPT,
        {
            "history": formatted_history,
            "user_query": user_query,
        },
        temperature=0.5,
    )
