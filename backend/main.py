from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import redis
from repo_loader import load_github_repo
from chunker import chunk_file
from embedder import embed_texts, embed_query
from database import get_connection, init_db, save_repo_and_chunks, get_all_repos, hybrid_search
from rag_engine import generate_code_answer
from cache import get_cached_answer, set_cached_answer, invalidate_repo_cache

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="CodeAtlas API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class RepoRequest(BaseModel):
    repo_url: str

class SearchRequest(BaseModel):
    repo_id: int
    query: str
    top_k: int = 5

class AskRequest(BaseModel):
    repo_id: int
    question: str
    top_k: int = 5

@app.get("/")
def home():
    return {"message": "CodeAtlas Backend is running!"}

@app.get("/health")
def health_check():
    status = {"postgres": "error", "redis": "error"}
    try:
        conn = get_connection()
        conn.close()
        status["postgres"] = "connected"
    except Exception as e:
        status["postgres"] = str(e)

    try:
        r = redis.Redis(host="localhost", port=6379, db=0)
        if r.ping():
            status["redis"] = "connected"
    except Exception as e:
        status["redis"] = str(e)

    return status

@app.post("/ingest")
def ingest_repo(request: RepoRequest):
    if not request.repo_url.startswith("https://github.com/"):
        raise HTTPException(status_code=400, detail="Please provide a valid public GitHub URL.")

    try:
        files = load_github_repo(request.repo_url)
        all_chunks = []
        for f in files:
            all_chunks.extend(chunk_file(f["file_path"], f["content"]))

        texts_to_embed = [f"File: {c['file_path']}\n{c['content']}" for c in all_chunks]
        embeddings = embed_texts(texts_to_embed)
        for chunk, emb in zip(all_chunks, embeddings):
            chunk["embedding"] = emb

        repo_id = save_repo_and_chunks(request.repo_url, len(files), all_chunks)
        invalidate_repo_cache(repo_id)

        return {
            "status": "indexed_with_vectors",
            "repo_id": repo_id,
            "repo_url": request.repo_url,
            "total_files": len(files),
            "total_chunks": len(all_chunks)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to ingest repo: {str(e)}")

@app.get("/repos")
def list_repos():
    return {"repositories": get_all_repos()}

@app.post("/search")
def search_codebase(request: SearchRequest):
    try:
        q_vec = embed_query(request.query)
        results = hybrid_search(request.repo_id, request.query, q_vec, request.top_k)
        return {
            "repo_id": request.repo_id,
            "query": request.query,
            "total_results": len(results),
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.post("/ask")
def ask_codebase(request: AskRequest):
    try:
        cached = get_cached_answer(request.repo_id, request.question, request.top_k)
        if cached:
            return {
                "repo_id": request.repo_id,
                "question": request.question,
                "answer": cached["answer"],
                "citations": cached["citations"],
                "cached": True
            }

        q_vec = embed_query(request.question)
        chunks = hybrid_search(request.repo_id, request.question, q_vec, request.top_k)
        answer = generate_code_answer(request.question, chunks)
        citations = [
            {
                "file_path": c["file_path"],
                "start_line": c["start_line"],
                "end_line": c["end_line"],
                "match_type": c["match_type"],
                "score": c["score"]
            }
            for c in chunks
        ]

        set_cached_answer(
            request.repo_id,
            request.question,
            request.top_k,
            {"answer": answer, "citations": citations}
        )

        return {
            "repo_id": request.repo_id,
            "question": request.question,
            "answer": answer,
            "citations": citations,
            "cached": False
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Q&A failed: {str(e)}")
