from uuid import uuid4
from .. import db


def add_document(title: str, content: str, source_url: str, source_name: str, license_note: str):
    text = content.strip()
    if not text:
        return 0
    # Small overlapping chunks keep context bounded on mobile deployments.
    words = text.split()
    chunks = []
    step, size = 180, 220
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + size]).strip()
        if chunk:
            chunks.append(chunk)
    with db.connect() as c:
        for chunk in chunks:
            exists = c.execute("SELECT id FROM knowledge_chunks WHERE source_url=? AND content=?", (source_url, chunk)).fetchone()
            if not exists:
                c.execute("INSERT INTO knowledge_chunks(id,title,content,source_url,source_name,license_note) VALUES(?,?,?,?,?,?)",
                          (str(uuid4()), title[:300], chunk, source_url, source_name[:120], license_note[:300]))
    return len(chunks)


def search_knowledge(query: str, limit: int = 4):
    terms = [t for t in query.lower().split() if len(t) > 2][:8]
    if not terms:
        return []
    clauses = " OR ".join(["lower(content) LIKE ?" for _ in terms] + ["lower(title) LIKE ?" for _ in terms])
    params = [f"%{t}%" for t in terms] * 2
    with db.connect() as c:
        rows = c.execute(f"SELECT title,content,source_url,source_name FROM knowledge_chunks WHERE {clauses} LIMIT ?", (*params, limit)).fetchall()
    return [dict(row) for row in rows]
