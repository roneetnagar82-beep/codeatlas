import os
import shutil
import subprocess
import tempfile

ALLOWED_EXTENSIONS = {
    ".py", ".cpp", ".c", ".h", ".hpp",
    ".js", ".jsx", ".ts", ".tsx",
    ".java", ".go", ".md", ".json", ".yml", ".yaml"
}

IGNORED_DIRS = {
    ".git", "node_modules", "venv", ".venv",
    "__pycache__", "dist", "build", ".next"
}

def load_github_repo(repo_url: str):
    temp_dir = tempfile.mkdtemp(prefix="codeatlas_")
    extracted_files = []

    try:
        subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, temp_dir],
            check=True,
            capture_output=True,
            text=True
        )

        for root, dirs, files in os.walk(temp_dir):
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext not in ALLOWED_EXTENSIONS:
                    continue

                full_path = os.path.join(root, file)
                if os.path.getsize(full_path) > 100_000:
                    continue

                rel_path = os.path.relpath(full_path, temp_dir)
                try:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    extracted_files.append({
                        "file_path": rel_path,
                        "lines": len(content.splitlines()),
                        "content": content
                    })
                except Exception:
                    continue
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    return extracted_files
