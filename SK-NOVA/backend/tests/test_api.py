import os
from fastapi.testclient import TestClient
from app.main import app, brain

client = TestClient(app)
from app import db
db.init_db()

def test_health_models():
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/v1/models").status_code == 200

def test_register_login_and_key_lifecycle():
    email = "u" + os.urandom(5).hex() + "@example.org"
    assert client.post("/v1/auth/register",json={"email":email,"password":"secure-pass-123"}).status_code == 200
    login = client.post("/v1/auth/login",json={"email":email,"password":"secure-pass-123"})
    assert login.status_code == 200
    h = {"Authorization":"Bearer "+login.json()["access_token"]}
    key = client.post("/v1/keys",headers=h,json={"label":"test"}).json()
    assert key["api_key"].startswith("sk_live_")
    assert len(client.get("/v1/keys",headers=h).json()["data"]) == 1
    assert client.delete("/v1/keys/"+key["id"],headers=h).status_code == 200

def test_conversation_storage():
    email = "u" + os.urandom(5).hex() + "@example.org"
    client.post("/v1/auth/register",json={"email":email,"password":"secure-pass-123"})
    token = client.post("/v1/auth/login",json={"email":email,"password":"secure-pass-123"}).json()["access_token"]
    h = {"Authorization":"Bearer "+token}
    conv = client.post("/v1/conversations",headers=h,json={"title":"test"}).json()
    assert client.post(f"/v1/conversations/{conv['id']}/messages",headers=h,json={"role":"user","content":"hello"}).status_code == 200
    assert len(client.get(f"/v1/conversations/{conv['id']}/messages",headers=h).json()["data"]) == 1

def test_chat_brain_adapter(monkeypatch):
    async def fake_chat(payload):
        return {"choices":[{"message":{"role":"assistant","content":"Hello"}}]}
    monkeypatch.setattr(brain,"chat",fake_chat)
    r = client.post("/v1/chat/completions",json={"messages":[{"role":"user","content":"Hi"}]})
    assert r.status_code == 200
    assert r.json()["choices"][0]["message"]["content"] == "Hello"

def test_streaming_rejected():
    r = client.post("/v1/chat/completions",json={"stream":True,"messages":[{"role":"user","content":"Hi"}]})
    assert r.status_code == 400


def test_knowledge_store_and_search():
    from app.brain.knowledge import add_document, search_knowledge
    from app import db
    db.init_db()
    add_document("Test quantum topic", "Quantum computing uses qubits for computation.", "https://example.org/quantum", "Test source", "test license")
    found = search_knowledge("quantum computing")
    assert found and found[0]["source_url"] == "https://example.org/quantum"
