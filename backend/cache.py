import hashlib
import json
import redis

REDIS_HOST = "localhost"
REDIS_PORT = 6379
CACHE_TTL_SECONDS = 3600

def _get_client():
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)

def _make_key(repo_id: int, question: str, top_k: int) -> str:
    normalized = " ".join(question.strip().lower().split())
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]
    return f"codeatlas:ask:{repo_id}:{top_k}:{digest}"

def get_cached_answer(repo_id: int, question: str, top_k: int) -> dict | None:
    try:
        client = _get_client()
        raw = client.get(_make_key(repo_id, question, top_k))
        return json.loads(raw) if raw else None
    except Exception:
        return None

def set_cached_answer(repo_id: int, question: str, top_k: int, payload: dict) -> None:
    try:
        client = _get_client()
        client.setex(_make_key(repo_id, question, top_k), CACHE_TTL_SECONDS, json.dumps(payload))
    except Exception:
        pass

def invalidate_repo_cache(repo_id: int) -> None:
    try:
        client = _get_client()
        keys = list(client.scan_iter(match=f"codeatlas:ask:{repo_id}:*"))
        if keys:
            client.delete(*keys)
    except Exception:
        pass
