import psycopg2
from psycopg2.extras import execute_values

DB_CONFIG = {
    "dbname": "codeatlas",
    "user": "admin",
    "password": "password123",
    "host": "localhost",
    "port": "5432"
}

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS repositories (
            id SERIAL PRIMARY KEY,
            repo_url TEXT UNIQUE NOT NULL,
            total_files INT NOT NULL,
            total_chunks INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS code_chunks (
            id SERIAL PRIMARY KEY,
            repo_id INT REFERENCES repositories(id) ON DELETE CASCADE,
            file_path TEXT NOT NULL,
            start_line INT NOT NULL,
            end_line INT NOT NULL,
            content TEXT NOT NULL
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

def save_repo_and_chunks(repo_url: str, total_files: int, chunks: list):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO repositories (repo_url, total_files, total_chunks)
            VALUES (%s, %s, %s)
            ON CONFLICT (repo_url) DO UPDATE
            SET total_files = EXCLUDED.total_files,
                total_chunks = EXCLUDED.total_chunks,
                created_at = CURRENT_TIMESTAMP
            RETURNING id;
        """, (repo_url, total_files, len(chunks)))
        repo_id = cur.fetchone()[0]

        cur.execute("DELETE FROM code_chunks WHERE repo_id = %s;", (repo_id,))

        if chunks:
            values = [
                (repo_id, c["file_path"], c["start_line"], c["end_line"], c["content"])
                for c in chunks
            ]
            execute_values(
                cur,
                "INSERT INTO code_chunks (repo_id, file_path, start_line, end_line, content) VALUES %s",
                values
            )
        conn.commit()
        return repo_id
    finally:
        cur.close()
        conn.close()

def get_all_repos():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, repo_url, total_files, total_chunks, created_at
        FROM repositories
        ORDER BY created_at DESC;
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "repo_url": r[1],
            "total_files": r[2],
            "total_chunks": r[3],
            "created_at": str(r[4])
        }
        for r in rows
    ]
