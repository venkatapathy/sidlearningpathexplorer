# SIDH Course Explorer (Pilot)

A RAG-based pilot bot for the [Skill India Digital Hub](https://www.skillindiadigital.gov.in/sector/list?forCourse=true) course catalog. Course creators can **chat** to discover courses and **browse/filter** qualifications. Built with FastAPI, Neo4j, and vanilla HTML/CSS/JS.

## Stack

- **Backend**: FastAPI, Neo4j (graph + vector index), Groq (default LLM), OpenAI-compatible embeddings
- **Frontend**: Single-page HTML/CSS/JS, SIDH-like design (mobile-first, accessible)

## Prerequisites

- Python 3.10+
- Neo4j 5.x (with vector index support for RAG; optional for browse-only)
- Groq API key ([groq.com](https://groq.com)) for chat
- OpenAI API key for embeddings (optional; uses placeholder vectors if not set)

## Setup

1. **Clone and create env**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set:

   - `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
   - `GROQ_API_KEY` (and optionally `GROQ_MODEL`)
   - `OPENAI_API_KEY` for embeddings (optional)
   - `CORS_ORIGINS` if you serve frontend from another origin

2. **Backend**

   ```bash
   cd backend
   pip install -r requirements.txt
   ```

   Load sample data (from repo root or `backend`):

   ```bash
   python scripts/ingest_csv.py
   ```

   Start API:

   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Frontend**

   - **Option A**: Open `frontend/index.html` in a browser and use an API proxy, or run the backend and open `http://localhost:8000` (FastAPI serves the frontend at `/` when present).
   - **Option B**: Serve frontend separately, e.g. `cd frontend && python -m http.server 5500`, and set `CORS_ORIGINS=http://localhost:5500` in `.env`.

   Then open the app (e.g. `http://localhost:8000` or `http://localhost:5500`) and use **Chat** or **Browse courses**.

## API

- `POST /api/chat` — body `{ "message": "..." }` → `{ "reply": "...", "courses": [...] }`
- `GET /api/courses` — query params: `sector`, `level`, `occupation`, `awarding_body`, `q`
- `GET /api/courses/{code}` — course detail
- `GET /api/filters` — distinct sectors, levels, occupations, awarding bodies
- `GET /health` — health check

## LLM and embeddings

- **LLM**: Default is **Groq**. Set `LLM_PROVIDER=openai` and `OPENAI_API_KEY` to use OpenAI. The LLM layer is extensible (see `backend/app/services/llm_service.py`).
- **Embeddings**: Uses OpenAI `text-embedding-3-small` when `OPENAI_API_KEY` is set; otherwise a deterministic placeholder so ingestion and RAG still run (quality will be limited).

## License

Pilot / internal use.
