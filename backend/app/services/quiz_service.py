"""Business logic service for AI Quiz generation and server-side evaluation."""

from typing import Any, Optional

from app.ai.llm import invoke_structured_chain
from app.ai.prompts.quiz_prompts import GENERATE_QUIZ_PROMPT
from app.repositories.document_repository import document_repository
from app.repositories.note_repository import note_repository
from app.repositories.quiz_repository import quiz_repository
from app.schemas.quiz_schema import (
    GenerateQuizRequest,
    GeneratedQuizOutput,
    SubmitQuizAttemptRequest,
)
from app.utils.exceptions import ApiError
from app.utils.mongo_utils import serialize_doc


def sanitize_quiz_for_client(quiz: dict[str, Any]) -> dict[str, Any]:
    """Strip correctAnswer and explanation so answers are never exposed pre-submission."""
    serialized = serialize_doc(quiz)
    raw_questions = serialized.get("questions") or []
    serialized["questions"] = [
        {
            "_id": q.get("_id"),
            "question": q.get("question", ""),
            "options": q.get("options", []),
        }
        for q in raw_questions
    ]
    return serialized


async def generate_quiz(user_id: str, payload: GenerateQuizRequest) -> dict[str, Any]:
    """Generate MCQs via Groq, validate options/answers, and persist Quiz."""
    material = ""
    derived_topic = (payload.topic or "").strip() or "General Knowledge"

    if payload.noteId:
        note = await note_repository.find_by_id_and_user(
            payload.noteId, user_id, populate_folder=False
        )
        if note:
            material = f"Title: {note.get('title', '')}\nContent:\n{note.get('content', '')}"
            derived_topic = note.get("title", derived_topic)
    elif payload.documentId:
        doc = await document_repository.find_document_by_id_and_user(
            payload.documentId, user_id
        )
        if doc:
            material = f"Document Title: {doc.get('title', '')}"
            derived_topic = doc.get("title", derived_topic)

    if not material and not (payload.topic and payload.topic.strip()):
        raise ApiError(400, "Please provide a topic, noteId or documentId to generate a quiz.")

    generated = await invoke_structured_chain(
        GENERATE_QUIZ_PROMPT,
        {
            "question_count": payload.questionCount,
            "topic": derived_topic,
            "difficulty": payload.difficulty,
            "difficulty_upper": payload.difficulty.upper(),
            "material_block": (
                f"Based on this study content:\n{material[:20000]}" if material else ""
            ),
        },
        GeneratedQuizOutput,
        temperature=0.3,
    )

    validated_questions: list[dict[str, Any]] = []
    for q in generated.questions[: payload.questionCount]:
        options = [opt.strip() for opt in q.options if opt.strip()]
        if len(options) < 2:
            continue
        correct = q.correctAnswer.strip()
        if correct not in options:
            # Match case-insensitively or fallback to first option to keep quiz gradeable
            lower_map = {opt.lower(): opt for opt in options}
            correct = lower_map.get(correct.lower(), options[0])
        validated_questions.append(
            {
                "question": q.question.strip(),
                "options": options,
                "correctAnswer": correct,
                "explanation": q.explanation.strip(),
            }
        )

    if not validated_questions:
        raise ApiError(502, "Failed to generate valid multiple-choice questions.")

    quiz = await quiz_repository.create_quiz(
        user_id=user_id,
        title=generated.title or f"{derived_topic} Quiz ({payload.difficulty.upper()})",
        description=generated.description or f"Assessment testing knowledge on {derived_topic}",
        topic=derived_topic,
        difficulty=payload.difficulty,
        questions=validated_questions,
        note_id=payload.noteId,
        document_id=payload.documentId,
    )
    return sanitize_quiz_for_client(quiz)


async def get_quizzes(user_id: str) -> list[dict[str, Any]]:
    """List user's quizzes without exposing correct answers."""
    quizzes = await quiz_repository.find_quizzes_by_user(user_id)
    return [sanitize_quiz_for_client(q) for q in quizzes]


async def get_quiz_by_id(user_id: str, quiz_id: str) -> dict[str, Any]:
    """Fetch a single quiz without exposing correct answers or explanations."""
    quiz = await quiz_repository.find_quiz_by_id_and_user(quiz_id, user_id)
    if not quiz:
        raise ApiError(404, "Quiz not found.")
    return sanitize_quiz_for_client(quiz)


async def submit_quiz_attempt(
    user_id: str, quiz_id: str, payload: SubmitQuizAttemptRequest
) -> dict[str, Any]:
    """Evaluate submitted quiz answers server-side and record attempt."""
    quiz = await quiz_repository.find_quiz_by_id_and_user(quiz_id, user_id)
    if not quiz:
        raise ApiError(404, "Quiz not found.")

    questions = quiz.get("questions") or []
    total_questions = len(questions)
    if total_questions == 0:
        raise ApiError(400, "Quiz has no questions to evaluate.")

    # Map submitted answers by questionIndex and validate bounds
    answer_map: dict[int, str] = {}
    for entry in payload.answers:
        if entry.questionIndex >= total_questions:
            raise ApiError(400, f"Invalid questionIndex: {entry.questionIndex}")
        answer_map[entry.questionIndex] = (entry.selectedOption or "").strip()

    correct_count = 0
    processed_answers: list[dict[str, Any]] = []
    weak_topics: list[str] = []

    for idx, q in enumerate(questions):
        selected_option = answer_map.get(idx, "")
        correct_answer = (q.get("correctAnswer") or "").strip()
        is_correct = bool(selected_option) and selected_option == correct_answer

        if is_correct:
            correct_count += 1
        else:
            q_text = q.get("question", "")
            weak_topics.append(f"Question {idx + 1}: {q_text[:60]}...")

        processed_answers.append(
            {
                "questionIndex": idx,
                "questionText": q.get("question", ""),
                "selectedOption": selected_option,
                "correctAnswer": correct_answer,
                "isCorrect": is_correct,
                "explanation": q.get("explanation", ""),
            }
        )

    percentage = round((correct_count / total_questions) * 100)
    attempt = await quiz_repository.create_attempt(
        quiz_id=quiz_id,
        user_id=user_id,
        answers=processed_answers,
        score=correct_count,
        total_questions=total_questions,
        percentage=percentage,
        weak_topics=weak_topics,
        time_spent_seconds=payload.timeSpentSeconds,
    )
    return serialize_doc(attempt)


async def get_quiz_attempts(
    user_id: str, quiz_id: Optional[str] = None
) -> list[dict[str, Any]]:
    """List quiz attempt history for user."""
    attempts = await quiz_repository.find_attempts_by_user(user_id, quiz_id=quiz_id)
    return serialize_doc(attempts)
