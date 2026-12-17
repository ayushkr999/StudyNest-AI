"""StudyNest AI FastAPI application entrypoint."""

import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.ai.embeddings import close_gemini_client
from app.ai.llm import close_groq_client
from app.ai.vector_store import close_pinecone_client, initialize_pinecone
from app.config.database import close_db, connect_db, is_db_connected
from app.config.settings import load_backend_env, settings

load_backend_env()
from app.middleware.error_handler import register_exception_handlers
from app.middleware.rate_limiter import register_rate_limiter
from app.repositories.career_repository import career_repository
from app.repositories.document_repository import document_repository
from app.repositories.flashcard_repository import flashcard_repository
from app.repositories.folder_repository import folder_repository
from app.repositories.note_repository import note_repository
from app.repositories.quiz_repository import quiz_repository
from app.repositories.study_room_repository import study_room_repository
from app.repositories.user_repository import user_repository
from app.routes import (
    ai_routes,
    auth_routes,
    career_routes,
    dashboard_routes,
    flashcard_routes,
    folder_routes,
    health_routes,
    note_routes,
    quiz_routes,
    rag_routes,
    study_room_routes,
    user_routes,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("studynest.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown lifecycle."""
    settings.uploads_path.mkdir(parents=True, exist_ok=True)
    await connect_db()
    if is_db_connected():
        await user_repository.ensure_indexes()
        await folder_repository.ensure_indexes()
        await note_repository.ensure_indexes()
        await document_repository.ensure_indexes()
        await flashcard_repository.ensure_indexes()
        await quiz_repository.ensure_indexes()
        await study_room_repository.ensure_indexes()
        await career_repository.ensure_indexes()
    else:
        logger.warning("Skipping MongoDB index creation because database is not connected.")
    await initialize_pinecone()
    logger.info(
        "StudyNest AI FastAPI Backend started (env=%s, client=%s, groq_model=%s, embed_model=%s, embed_dim=%s, pinecone_index=%s)",
        settings.runtime_env,
        settings.CLIENT_URL,
        settings.GROQ_MODEL,
        settings.GEMINI_EMBEDDING_MODEL,
        settings.GEMINI_EMBEDDING_DIM,
        settings.PINECONE_INDEX_NAME,
    )
    yield
    await close_groq_client()
    await close_gemini_client()
    await close_pinecone_client()
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the StudyNest AI FastAPI application."""
    app = FastAPI(
        title="StudyNest AI API",
        version="2.0.0",
        description="Python FastAPI MVC Monolith Backend for StudyNest AI",
        lifespan=lifespan,
    )

    register_rate_limiter(app)
    register_exception_handlers(app)

    # Register CORSMiddleware last so it runs outermost (handles OPTIONS preflights
    # and attaches CORS headers even on 401/429/500 responses).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    settings.uploads_path.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(settings.uploads_path)), name="uploads")

    app.include_router(health_routes.router, prefix="/api")
    app.include_router(auth_routes.router, prefix="/api/auth")
    app.include_router(user_routes.router, prefix="/api/users")
    app.include_router(folder_routes.router, prefix="/api/folders")
    app.include_router(note_routes.router, prefix="/api/notes")
    app.include_router(ai_routes.router, prefix="/api/ai")
    app.include_router(rag_routes.router, prefix="/api/rag")
    app.include_router(flashcard_routes.router, prefix="/api/flashcards")
    app.include_router(quiz_routes.router, prefix="/api/quizzes")
    app.include_router(study_room_routes.router, prefix="/api/rooms")
    app.include_router(career_routes.router, prefix="/api/career")
    app.include_router(dashboard_routes.router, prefix="/api/dashboard")
    app.include_router(study_room_routes.ws_router)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", settings.PORT))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)
