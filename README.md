<div align="center">

# 🪺 StudyNest AI

### Learn Smarter. Remember Longer.

An AI-powered collaborative learning, RAG study assistant, and career readiness platform with smart notes, PDF question answering (RAG), flashcards, quizzes, real-time study rooms, and Job Description vs Resume analysis.

[![Live Demo](https://img.shields.io/badge/Live-Demo-brightgreen?style=for-the-badge)](https://studynest-3zx8s6boc-devayush761-7213s-projects.vercel.app/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

## 🛠️ Tech Stack

![React](https://img.shields.io/badge/React_19-20232A?logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
![Redux Toolkit](https://img.shields.io/badge/Redux_Toolkit-764ABC?logo=redux&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)

![Python](https://img.shields.io/badge/Python_3-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?logo=mongodb&logoColor=white)
![WebSockets](https://img.shields.io/badge/WebSockets-010101?logo=socketdotio&logoColor=white)

![Groq](https://img.shields.io/badge/Groq_API-F55036?logo=openai&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![Pinecone](https://img.shields.io/badge/Pinecone-000000?logo=pinecone&logoColor=white)

![JWT](https://img.shields.io/badge/JWT-000000?logo=jsonwebtokens&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?logo=vercel&logoColor=white)
![Render](https://img.shields.io/badge/Render-46E3B7?logo=render&logoColor=black)

[Live Demo](https://studynest-3zx8s6boc-devayush761-7213s-projects.vercel.app/) · [Report a Bug](https://github.com/ayushkr999/StudyNest-AI/issues) · [Request a Feature](https://github.com/ayushkr999/StudyNest-AI/issues)

</div>

---

## 🔎 Overview

Students often manage notes, PDFs, revision materials, career prep, and study groups across multiple disconnected platforms.

**StudyNest AI** brings everything together into a unified learning workspace built with **React 19 + Vite + Redux Toolkit + Tailwind CSS** and a **Python FastAPI MVC Monolith Backend** powered by **Groq API**, **Gemini Embeddings API**, and **Pinecone**.

With StudyNest AI, users can:

- Create and organize Markdown notes with folders.
- Generate summaries, Feynman explanations, flashcards, and quizzes using Groq LLM.
- Upload PDFs and ask questions based on their content using Retrieval-Augmented Generation (RAG) with Pinecone.
- Get context-aware answers with source page references across one or multiple PDFs.
- Collaborate with other students through real-time WebSocket study rooms with an integrated AI tutor.
- Analyze resumes against job descriptions using the AI Career Assistant.
- Track learning progress through an interactive analytics dashboard.

> **Note:** The backend is hosted on a free-tier Render service. The first request after inactivity may take 30–60 seconds while the server wakes up.

---

## ✨ Key Features

### 📝 Smart Notes & Folders

- Create, edit, search, pin, and archive notes.
- Organize notes into folders with full ownership authorization.
- Markdown editor with live preview and 700ms debounced autosave.

### 🤖 AI Study Assistant (Groq + LangChain)

- Generate summaries of individual notes and folders.
- Explain complex concepts using the Feynman technique.
- Generate exam-oriented questions and last-minute revision notes.
- Interactive conversational study sessions.

### 📚 PDF Chat (Retrieval-Augmented Generation)

- Upload and manage PDF study materials (`PyMuPDF`).
- Split documents into overlapping chunks with LangChain `RecursiveCharacterTextSplitter`.
- Generate 768-dimensional embeddings via Google Gemini Embeddings API (`gemini-embedding-001` via `google-genai`, `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`).
- Semantic search over document chunks stored in **Pinecone** (`studynest-ai` 768-dim index) with user-level and document-level metadata filtering.
- Context-aware Groq answers with source page references across single or multiple selected PDFs.

### 🗂️ Flashcards & Spaced Repetition

- Create flashcard decks manually or generate them using Groq AI.
- Interactive 3D flip-card experience.
- Track mastered and pending cards with spaced-repetition scheduling.

### 🎯 AI Quiz Generator

- Generate topic-based multiple-choice quizzes via Groq (`Easy`, `Medium`, `Hard`).
- Timed attempts with automatic server-side evaluation (answers hidden prior to submission).
- Detailed answer explanations, performance tracking, and weak-topic identification.

### 👥 Collaborative Study Rooms (Native WebSockets)

- Create study rooms with unique 6-character join codes.
- Real-time messaging using native FastAPI WebSockets (`/ws/rooms`) with authenticated connections.
- Live member presence and persisted MongoDB chat history.
- Integrated AI tutor powered by Groq using `@ai` or `/ai` commands.

### 💼 AI Career Assistant (JD vs Resume Analysis)

- Upload a PDF resume (extracted with PyMuPDF) or reuse a saved resume and paste a target job description.
- Deterministic skill alias normalization (`JS → JavaScript`, `ReactJS → React`, `Node → Node.js`).
- Deterministic + Gemini Embeddings (`gemini-embedding-001`) semantic match scoring with a detailed scoring breakdown.
- Matched, missing, and partially matched skills detection plus missing keyword suggestions.
- Non-fabricating Groq improvement coaching and persisted analysis history (`/api/career`).

### 📊 Learning Dashboard

- MongoDB aggregation overview of notes, folders, PDFs, flashcards, and quizzes.
- Flashcard mastery and quiz performance statistics.
- Quick access to recently accessed learning materials.

---

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, Redux Toolkit, React Router, Tailwind CSS, Axios |
| Backend | Python 3, FastAPI, Pydantic v2, Uvicorn, Async REST APIs |
| Database | MongoDB Atlas, PyMongo Async (`AsyncMongoClient`) |
| Authentication | JWT, bcrypt, HTTP-only cookies |
| Generative AI | Groq API (`https://api.groq.com/openai/v1`), OpenAI Python SDK (`AsyncOpenAI`), LangChain |
| RAG & Embeddings | PyMuPDF (`fitz`), LangChain Text Splitter, Gemini Embeddings API (`gemini-embedding-001`, 768-d via `google-genai`) |
| Vector Database | Pinecone (`studynest-ai`, 768-d cosine similarity) |
| Real-time Communication | Native FastAPI WebSockets |
| Deployment | Vercel (Frontend), Render (Backend) |

---

## 🏗️ Architecture Overview

The backend follows a strict **MVC-inspired modular monolith** separating routes, controllers, services, repositories, schemas, and centralized AI components.

```text
┌────────────────────────────────────────────────────────┐
│                   React 19 Frontend                    │
│    Redux Toolkit • Tailwind CSS • Native WebSocket     │
└───────────────────────────▲────────────────────────────┘
                            │ HTTPS / WSS
┌───────────────────────────▼────────────────────────────┐
│             StudyNest FastAPI MVC Backend              │
│  Routes ─▶ Controllers ─▶ Services ─▶ Repositories     │
│             └─▶ Centralized AI (Groq / Gemini Embed / Pinecone)
└──────▲────────────────────▲────────────────────▲───────┘
       │                    │                    │
┌──────▼───────┐     ┌──────▼───────┐     ┌──────▼───────┐
│MongoDB Atlas │     │   Pinecone   │     │   Groq API   │
│App Database  │     │ Vector Index │     │LLM Inference │
└──────────────┘     └──────────────┘     └──────────────┘
```

---

## 🧠 How the RAG Pipeline Works

### 1. Document Ingestion

```mermaid
flowchart LR
    A[PDF Upload] --> B[PyMuPDF Page Extraction]
    B --> C[LangChain Text Splitter]
    C --> D[Gemini Embeddings API 768-d]
    D --> E[(Pinecone Index)]
```

1. The user uploads a PDF document.
2. Text and page numbers are extracted using `PyMuPDF`.
3. Extracted content is split into overlapping chunks via LangChain `RecursiveCharacterTextSplitter`.
4. `gemini-embedding-001` (`RETRIEVAL_DOCUMENT`) generates 768-dimensional embeddings for each chunk.
5. Vectors and metadata (`user_id`, `document_id`, `filename`, `page_number`, `chunk_index`) are upserted into Pinecone.

### 2. Retrieval and Answer Generation

```mermaid
flowchart TD
    A[User Question] --> B[Gemini RETRIEVAL_QUERY Embedding]
    B --> C[Pinecone Similarity Search]
    D[(Pinecone Index)] --> C
    C --> E[Retrieve Filtered Chunks]
    E --> F[Groq LLM via AsyncOpenAI]
    F --> G[Grounded Answer + Page Sources]
    G --> H[(MongoDB Chat History)]
```

1. The user's question is embedded with `gemini-embedding-001` (`RETRIEVAL_QUERY`, 768 dims).
2. Pinecone performs cosine similarity search with strict `user_id` and selected `document_id` metadata filters.
3. Relevant chunks are injected into a structured RAG prompt and sent to Groq.
4. Grounded answers, source page citations, and conversation history are returned and persisted in MongoDB.

---

## 📁 Project Structure

```text
StudyNest-AI/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/            # config.py re-exporting settings
│   │   ├── config/          # settings.py, database.py (PyMongo Async)
│   │   ├── models/          # MongoDB collection builders
│   │   ├── schemas/         # Pydantic v2 request/response schemas
│   │   ├── routes/          # FastAPI APIRouter endpoints + WebSocket routes
│   │   ├── controllers/     # Request orchestration & ApiResponse envelopes
│   │   ├── services/        # Business logic, RAG, career matching, spaced repetition
│   │   ├── repositories/    # MongoDB CRUD & aggregation pipelines
│   │   ├── ai/              # Groq AsyncOpenAI LLM, Gemini Embeddings, Pinecone, prompts/
│   │   ├── websockets/      # Native WebSocket room connection manager
│   │   ├── middleware/      # Centralized error handler & SlowAPI rate limiting
│   │   ├── dependencies/    # JWT cookie & Bearer auth dependencies
│   │   └── utils/           # ApiResponse, exceptions, ObjectId, PyMuPDF helpers
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── app/             # Redux store
│   │   ├── components/      # Shared UI & layout components
│   │   ├── features/        # Redux Toolkit slices (incl. careerSlice)
│   │   ├── pages/           # React pages (incl. CareerAssistantPage)
│   │   └── services/        # api.js (Axios), socket.js (Native WebSocket)
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example
│
├── README.md
└── .gitignore
```

---

## ⚙️ Getting Started

### Prerequisites

- Python 3.11+
- Node.js 20+ & npm 10+
- MongoDB Atlas account
- Groq API key
- Pinecone account & API key

### 1. Clone the repository

```bash
git clone https://github.com/ayushkr999/StudyNest-AI.git
cd StudyNest-AI
```

### 2. Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows (or: source .venv/bin/activate)
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup (React + Vite)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open your browser and visit `http://localhost:5173`.

---

## 🔐 Environment Variables

**backend/.env** (see [backend/.env.example](./backend/.env.example))

```env
PORT=8000
ENVIRONMENT=development
CLIENT_URL=http://localhost:5173

MONGO_URI=your_mongodb_connection_string
JWT_SECRET=your_jwt_secret
JWT_EXPIRES_IN=7d

GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_BASE_URL=https://api.groq.com/openai/v1

GEMINI_API_KEY=your_gemini_api_key
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
GEMINI_EMBEDDING_DIM=768

PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=studynest-ai
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1

STORAGE_PROVIDER=local
STORAGE_DIR=uploads
```

**frontend/.env** (see [frontend/.env.example](./frontend/.env.example))

```env
VITE_API_URL=http://localhost:8000/api
VITE_WS_URL=ws://localhost:8000
```

> ⚠️ Never commit `.env` files or API secrets to version control. Ensure `.env` remains in `.gitignore`.

---

## 🔌 API Overview

| Route Prefix | Description |
|---|---|
| `/api/health` | Service & MongoDB health check |
| `/api/auth` | Registration, login, logout, session handling |
| `/api/users` | Authenticated user profile management |
| `/api/folders` | Folder management |
| `/api/notes` | Notes CRUD, pin, archive, search |
| `/api/ai` | Summaries, Feynman explanations, exam questions, AI study chat |
| `/api/rag` | PDF upload, chunking, Pinecone indexing, and RAG Q&A |
| `/api/flashcards` | Flashcard deck management, spaced repetition, and Groq generation |
| `/api/quizzes` | Quiz generation, timed attempts, evaluation, and analytics |
| `/api/rooms` & `/api/study-rooms` | Study room management + `/ws/rooms` WebSockets |
| `/api/career` | AI Career Assistant (JD vs Resume analysis & history) |
| `/api/dashboard` | Learning statistics and progress |

---

## 🛡️ Security

- JWT authentication using HTTP-only cookies and Bearer fallback.
- Password hashing with bcrypt.
- Protected routes through FastAPI dependency injection (`dependencies/auth.py`).
- Pydantic v2 request validation and centralized exception handling.
- SlowAPI rate limiting.
- PDF upload validation and per-user data isolation.
- User-scoped Pinecone metadata filtering (`user_id`, `document_id`) to isolate uploaded PDFs.

---

## 🚀 Deployment (Vercel + Render)

| Component | Platform |
|---|---|
| Frontend | [Vercel](https://vercel.com/) |
| Backend | [Render](https://render.com/) |
| Database | [MongoDB Atlas](https://www.mongodb.com/atlas) |
| Vector Database | [Pinecone](https://www.pinecone.io/) |
| AI Inference | [Groq](https://groq.com/) |

### Backend on Render
- **Root Directory**: `backend`
- **Runtime**: `Python 3`
- **Build Command**: `pip install --no-cache-dir -r requirements.txt`
- **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Required Env Vars**: `ENVIRONMENT=production`, `CLIENT_URL`, `MONGO_URI`, `JWT_SECRET`, `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-120b`, `GROQ_BASE_URL=https://api.groq.com/openai/v1`, `GEMINI_API_KEY`, `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`, `GEMINI_EMBEDDING_DIM=768`, `PINECONE_API_KEY`, `PINECONE_INDEX_NAME=studynest-ai`, `PINECONE_CLOUD=aws`, `PINECONE_REGION=us-east-1`

### Frontend on Vercel
- **Root Directory**: `frontend`
- **Framework Preset**: `Vite`
- **Build Command**: `npm run build`
- **Output Directory**: `dist`
- **Required Env Vars**: `VITE_API_URL=https://<your-render-service>.onrender.com/api`, `VITE_WS_URL=wss://<your-render-service>.onrender.com`

### Live Application

[🚀 Open StudyNest AI](https://studynest-3zx8s6boc-devayush761-7213s-projects.vercel.app/)

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

1. Fork the repository.
2. Create your feature branch:

   ```bash
   git checkout -b feature/your-feature
   ```

3. Commit your changes:

   ```bash
   git commit -m "feat: add your feature"
   ```

4. Push to the branch:

   ```bash
   git push origin feature/your-feature
   ```

5. Open a Pull Request.

---

## 📄 License

Distributed under the MIT License. See the [LICENSE](./LICENSE) file for more information.

---

## 👨‍💻 Author

**Ayush Kumar**

B.Tech Information Technology  
Birsa Institute of Technology, Sindri

[![GitHub](https://img.shields.io/badge/GitHub-ayushkr999-181717?logo=github)](https://github.com/ayushkr999)

---

<div align="center">

⭐ If you find this project useful, consider giving it a star!

**Built with ❤️ by Ayush Kumar**

</div>
