from fastapi.testclient import TestClient
from app.main import app
import app.main as main_module

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_chat_validation_rejects_empty_message():
    assert client.post("/chat", json={"session_id":"s1","message":""}).status_code == 422

def test_chat_validation_rejects_missing_session():
    assert client.post("/chat", json={"message":"hello"}).status_code == 422

def test_chat_endpoint_with_mock(monkeypatch):
    monkeypatch.setattr(main_module, "chat", lambda sid, msg: {
        "session_id":sid,"answer":"Mock answer","intent":"general","sources":[],
        "escalated":False,"escalation_reason":"","message_id":1
    })
    response = client.post("/chat", json={"session_id":"test-session","message":"Hello"})
    assert response.status_code == 200
    assert response.json()["answer"] == "Mock answer"

def test_feedback_validation_rejects_unknown_rating():
    assert client.post("/feedback", json={"session_id":"s1","rating":"maybe"}).status_code == 422

def test_feedback_validation_rejects_missing_session():
    assert client.post("/feedback", json={"rating":"helpful"}).status_code == 422

def test_history_endpoint_shape():
    response = client.get("/history/nonexistent-session")
    assert response.status_code == 200
    assert response.json()["session_id"] == "nonexistent-session"

def test_admin_knowledge_requires_token():
    assert client.get("/admin/knowledge").status_code == 401

def test_admin_conversations_requires_token():
    assert client.get("/admin/conversations").status_code == 401

def test_admin_page_loads():
    assert client.get("/admin").status_code == 200

def test_chat_page_loads():
    assert client.get("/").status_code == 200
