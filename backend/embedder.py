from sentence_transformers import SentenceTransformer

_model = None

def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model

def embed_texts(texts: list[str]) -> list[str]:
    if not texts:
        return []
    model = get_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return ["[" + ",".join(f"{float(x):.6f}" for x in vec) + "]" for vec in vectors]

def embed_query(query: str) -> str:
    return embed_texts([query])[0]
