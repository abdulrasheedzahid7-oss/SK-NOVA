import argparse, json, hashlib
from pathlib import Path

def prepare(source: Path, target: Path):
    seen=set(); count=0
    target.parent.mkdir(parents=True,exist_ok=True)
    with source.open(encoding="utf-8") as src, target.open("w",encoding="utf-8") as out:
        for number,line in enumerate(src,1):
            if not line.strip(): continue
            try: item=json.loads(line)
            except json.JSONDecodeError as exc: raise ValueError(f"Invalid JSON at line {number}") from exc
            prompt=str(item.get("prompt","")).strip()
            completion=str(item.get("completion","")).strip()
            if not prompt or not completion: continue
            digest=hashlib.sha256((prompt+"\0"+completion).encode()).hexdigest()
            if digest in seen: continue
            seen.add(digest)
            out.write(json.dumps({"prompt":prompt,"completion":completion},ensure_ascii=False)+"\n")
            count+=1
    return count

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True);p.add_argument("--output",required=True)
    a=p.parse_args();print(f"Prepared {prepare(Path(a.input),Path(a.output))} unique examples.")
