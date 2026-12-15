# CodeAtlas

CodeAtlas indexes public GitHub repositories for hybrid code search (semantic + full-text) and grounded Q&A with file and line-level citations.

## Stack
- Backend: Python, FastAPI, PostgreSQL (pgvector), Redis, Gemini API
- Frontend: React, Vite, Custom Dark CSS
- Search: Vector similarity + PostgreSQL full-text search merged with Reciprocal Rank Fusion (RRF)

## Run Locally
1. Start Postgres and Redis: `docker compose up -d`
2. Backend (`backend/`): create venv, install `requirements.txt`, add `GEMINI_API_KEY` in `.env`, run `uvicorn main:app --reload`
3. Frontend (`frontend/`): run `npm install` then `npm run dev`
