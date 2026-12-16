# StudyNest AI — Python FastAPI Backend

Modular Monolith backend built with **Python**, **FastAPI**, **Uvicorn**, **Pydantic**, and **PyMongo Async API** following an MVC-inspired layered architecture (`routes → controllers → services → repositories → models` + centralized `ai/`).

## Stack

- **Web Framework**: FastAPI + Uvicorn (ASGI)
- **Database**: MongoDB Atlas (`pymongo.AsyncMongoClient`)
- **Auth**: HS256 JWT + HTTP-only cookies + `bcrypt`
- **LLM Text Generation**: Groq API (OpenAI-compatible `https://api.groq.com/openai/v1`) via `AsyncOpenAI`
- **Embeddings**: Gemini Embeddings API (`gemini-embedding-001`, 768 dimensions via `google-genai`)
- **Vector Store**: Pinecone (`studynest-ai` 768-dim serverless cosine index)
- **PDF Processing**: PyMuPDF (`pymupdf`) + LangChain `RecursiveCharacterTextSplitter`
- **Real-Time**: Native FastAPI WebSockets (`/ws/rooms`)

## Local Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Health check: `GET http://localhost:8000/api/health`

## Render Deployment Configuration

- **Root Directory**: `backend`
- **Runtime**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/api/health`
