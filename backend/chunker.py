def chunk_file(file_path: str, content: str, chunk_size: int = 60, overlap: int = 10):
    lines = content.splitlines()
    if not lines:
        return []

    chunks = []
    start = 0
    total_lines = len(lines)

    while start < total_lines:
        end = min(start + chunk_size, total_lines)
        chunk_text = "\n".join(lines[start:end]).strip()
        if chunk_text:
            chunks.append({
                "file_path": file_path,
                "start_line": start + 1,
                "end_line": end,
                "content": chunk_text
            })
        if end == total_lines:
            break
        start += chunk_size - overlap

    return chunks
