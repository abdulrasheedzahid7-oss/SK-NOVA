from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from . import db
from .config import settings
from .schemas import RegisterBody, LoginBody, KeyBody, ChatBody, ConversationBody, MessageSaveBody
from .security import hash_password, verify_password, digest_token, new_session_token, new_api_key, session_ttl_seconds
from .auth import require_session, require_api_user
from .brain.model_client import ModelClient, BrainUnavailable
from .brain.ensemble import EnsembleClient
from .brain.model_discovery import search_public_models
from .brain.prompt import build_messages
from .brain.knowledge import search_knowledge, add_document

app = FastAPI(title=settings.app_name, version="0.2.0", description="SK NOVA AI Platform API")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_credentials=False, allow_methods=["GET","POST","DELETE"],
                   allow_headers=["Authorization","Content-Type"])
brain = EnsembleClient(ModelClient())
WEB = Path(__file__).resolve().parents[2] / "web"

@app.on_event("startup")
def startup():
    db.init_db()

@app.get("/")
def home():
    return FileResponse(WEB / "index.html")
@app.get("/style.css")
def style():
    return FileResponse(WEB / "style.css", media_type="text/css")
@app.get("/app.js")
def script():
    return FileResponse(WEB / "app.js", media_type="application/javascript")
@app.get("/health")
def health():
    return {"status":"ok","service":"sk-nova","version":"1.0.0"}
@app.get("/v1/models")
def models(_user=Depends(require_api_user)):
    return {"object":"list","data":[{"id":settings.model_name,"object":"model","owned_by":"sk-nova"}]}

@app.get("/v1/model-catalog/search")
async def model_catalog_search(q: str = "", limit: int = 20, _user=Depends(require_api_user)):
    """Search public model metadata; this does not download or run model weights."""
    try:
        data = await search_public_models(q, limit)
        return {"object":"list","source":"huggingface_hub_metadata","data":data}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

@app.post("/v1/auth/register")
def register(body: RegisterBody):
    uid = str(uuid4())
    with db.connect() as c:
        try:
            c.execute("INSERT INTO users(id,email,password_hash) VALUES(?,?,?)",
                      (uid,body.email.lower(),hash_password(body.password)))
        except Exception as exc:
            if "UNIQUE" in str(exc).upper():
                raise HTTPException(status_code=409,detail="Email already registered")
            raise
    return {"id":uid,"email":body.email.lower(),"created":True}

@app.post("/v1/auth/login")
def login(body: LoginBody):
    with db.connect() as c:
        user = c.execute("SELECT id,password_hash FROM users WHERE email=?",(body.email.lower(),)).fetchone()
    if not user or not verify_password(body.password,user["password_hash"]):
        raise HTTPException(status_code=401,detail="Invalid email or password")
    token = new_session_token()
    expiry = datetime.now(timezone.utc) + timedelta(seconds=session_ttl_seconds())
    with db.connect() as c:
        c.execute("INSERT INTO sessions(id,user_id,token_hash,expires_at) VALUES(?,?,?,?)",
                  (str(uuid4()),user["id"],digest_token(token),expiry.isoformat()))
    return {"access_token":token,"token_type":"bearer","expires_in":session_ttl_seconds()}

@app.post("/v1/keys")
def create_key(body: KeyBody, user_id=Depends(require_session)):
    key = new_api_key(); kid = str(uuid4())
    with db.connect() as c:
        c.execute("INSERT INTO api_keys(id,user_id,label,prefix,key_hash) VALUES(?,?,?,?,?)",
                  (kid,user_id,body.label,key[:16],digest_token(key)))
    return {"id":kid,"label":body.label,"api_key":key,"warning":"Copy now; it cannot be shown again."}

@app.get("/v1/keys")
def list_keys(user_id=Depends(require_session)):
    with db.connect() as c:
        rows = c.execute("SELECT id,label,prefix,created_at,revoked_at FROM api_keys WHERE user_id=? ORDER BY created_at DESC",(user_id,)).fetchall()
    return {"data":[dict(r) for r in rows]}

@app.delete("/v1/keys/{key_id}")
def revoke_key(key_id: str, user_id=Depends(require_session)):
    with db.connect() as c:
        cur = c.execute("UPDATE api_keys SET revoked_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=? AND revoked_at IS NULL",(key_id,user_id))
    if not cur.rowcount:
        raise HTTPException(status_code=404,detail="API key not found")
    return {"revoked":True,"id":key_id}

@app.get("/v1/conversations")
def conversations(user_id=Depends(require_session)):
    with db.connect() as c:
        rows = c.execute("SELECT id,title,created_at,updated_at FROM conversations WHERE user_id=? ORDER BY updated_at DESC",(user_id,)).fetchall()
    return {"data":[dict(r) for r in rows]}

@app.post("/v1/conversations")
def create_conversation(body: ConversationBody, user_id=Depends(require_session)):
    cid = str(uuid4())
    with db.connect() as c:
        c.execute("INSERT INTO conversations(id,user_id,title) VALUES(?,?,?)",(cid,user_id,body.title))
    return {"id":cid,"title":body.title}

@app.get("/v1/conversations/{conversation_id}/messages")
def get_messages(conversation_id: str, user_id=Depends(require_session)):
    with db.connect() as c:
        owner = c.execute("SELECT id FROM conversations WHERE id=? AND user_id=?",(conversation_id,user_id)).fetchone()
        if not owner: raise HTTPException(status_code=404,detail="Conversation not found")
        rows = c.execute("SELECT id,role,content,created_at FROM messages WHERE conversation_id=? ORDER BY created_at",(conversation_id,)).fetchall()
    return {"data":[dict(r) for r in rows]}

@app.post("/v1/conversations/{conversation_id}/messages")
def save_message(conversation_id: str, body: MessageSaveBody, user_id=Depends(require_session)):
    mid = str(uuid4())
    with db.connect() as c:
        owner = c.execute("SELECT id FROM conversations WHERE id=? AND user_id=?",(conversation_id,user_id)).fetchone()
        if not owner: raise HTTPException(status_code=404,detail="Conversation not found")
        c.execute("INSERT INTO messages(id,conversation_id,role,content) VALUES(?,?,?,?)",(mid,conversation_id,body.role,body.content))
        c.execute("UPDATE conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=?",(conversation_id,))
    return {"id":mid,"saved":True}

@app.get("/v1/knowledge/search")
def knowledge_search(q: str, limit: int = 4, _user=Depends(require_api_user)):
    if not q.strip(): raise HTTPException(status_code=400, detail="Query is required")
    return {"data": search_knowledge(q, max(1, min(limit, 10)))}

@app.post("/v1/knowledge/documents")
def knowledge_add(body: dict, _user=Depends(require_session)):
    required = ["title", "content", "source_url", "source_name", "license_note"]
    if any(not isinstance(body.get(k), str) or not body[k].strip() for k in required):
        raise HTTPException(status_code=422, detail="title, content, source_url, source_name and license_note are required")
    count = add_document(*(body[k] for k in required))
    return {"chunks_added": count}

@app.post("/v1/chat/completions")
async def chat(body: ChatBody, _user=Depends(require_api_user)):
    if body.stream: raise HTTPException(status_code=400,detail="Streaming is not implemented yet.")
    if sum(len(m.content) for m in body.messages) > settings.max_input_chars:
        raise HTTPException(status_code=413,detail="Input too large")
    payload = body.model_dump(exclude={"strategy"})
    payload["model"] = body.model or settings.model_name
    payload["nova_strategy"] = body.strategy
    last_user = next((m.content for m in reversed(body.messages) if m.role == "user"), "")
    retrieved = search_knowledge(last_user, 4)
    payload["messages"] = build_messages(body.messages, retrieved)
    payload["stream"] = False
    try:
        result = await brain.chat(payload)
        result.setdefault("id","chatcmpl-"+uuid4().hex)
        result.setdefault("object","chat.completion")
        result.setdefault("model",payload["model"])
        return result
    except BrainUnavailable as exc:
        raise HTTPException(status_code=503,detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc)) from exc
