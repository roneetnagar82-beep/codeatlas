import os
from google import genai

def generate_code_answer(question: str, chunks: list[dict]) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "PASTE_YOUR_KEY_HERE":
        raise ValueError("GEMINI_API_KEY is missing in backend/.env")

    if not chunks:
        return "No relevant code chunks were found in this repository to answer your question."

    context_blocks = []
    for idx, c in enumerate(chunks, start=1):
        header = f"[Chunk {idx} | {c['file_path']}:{c['start_line']}-{c['end_line']}]"
        context_blocks.append(f"{header}\n{c['content']}")

    context_text = "\n\n---\n\n".join(context_blocks)

    prompt = f"""You are CodeAtlas, an expert senior software engineer analyzing a codebase.
Answer the user's question accurately using ONLY the retrieved code chunks below.
Always cite the exact file paths and line numbers in the format `file_path:start_line-end_line`.
If the provided chunks do not contain enough information, clearly state what is missing.

Retrieved Code Chunks:
{context_text}

User Question: {question}
"""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text
