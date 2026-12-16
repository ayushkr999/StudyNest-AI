"""LangChain prompt templates for AI Quiz and Flashcard generation."""

from langchain_core.prompts import ChatPromptTemplate

GENERATE_QUIZ_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are StudyNest AI's expert examination designer. Return valid JSON matching the requested schema.",
        ),
        (
            "human",
            """Generate an academic quiz consisting of {question_count} multiple-choice questions (MCQs).
Topic: {topic}
Difficulty: {difficulty}
{material_block}

Requirements:
- Each question must have exactly 4 distinct options.
- `correctAnswer` MUST be the exact string of one of the 4 `options`.
- Include a clear `explanation` explaining why the correct answer is right and why others are incorrect.
- Title format: "{topic} Quiz ({difficulty_upper})"
- Return structured output matching the schema: title, description, questions (question, options, correctAnswer, explanation).""",
        ),
    ]
)

GENERATE_FLASHCARDS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are StudyNest AI, an expert spaced-repetition flashcard curator. Return valid JSON matching the requested schema.",
        ),
        (
            "human",
            """Generate exactly {count} high-yield study flashcards based on this material:
{source_text}

Requirements:
- Each card must have: `front` (question/prompt), `back` (clear answer), `hint` (concise memory cue), `difficulty` ("easy", "medium", or "hard").
- Focus on active recall, core definitions, mechanisms, and key exam facts.
- Return structured output under `cards`.""",
        ),
    ]
)
