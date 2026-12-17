import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db
from app.brain.knowledge import add_document

p=argparse.ArgumentParser(); p.add_argument("--input",default="training/online_knowledge.jsonl"); a=p.parse_args()
db.init_db(); count=0
with Path(a.input).open(encoding="utf-8") as f:
    for line_no,line in enumerate(f,1):
        if not line.strip(): continue
        item=json.loads(line)
        count += add_document(item["title"],item["content"],item["source_url"],item["source_name"],item["license_note"])
print(f"Imported {count} knowledge chunks.")
