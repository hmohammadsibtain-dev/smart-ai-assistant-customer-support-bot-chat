from pathlib import Path
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.config import APP_NAME, ADMIN_TOKEN, KB_DIR
from app.database import init_db, get_db
from app.services.support import chat, get_history, retriever

app = FastAPI(title=APP_NAME, version="1.0.0", description="AI-powered customer support chatbot with RAG.")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.on_event("startup")
def startup():
    init_db()

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)

class FeedbackRequest(BaseModel):
    session_id: str
    message_id: int | None = None
    rating: str = Field(pattern="^(helpful|not_helpful)$")
    comment: str = ""

class ArticleRequest(BaseModel):
    filename: str = Field(min_length=3, max_length=100)
    category: str = Field(min_length=2, max_length=40)
    title: str = Field(min_length=2, max_length=120)
    content: str = Field(min_length=10, max_length=12000)

def verify_admin(token: str | None):
    if not token or token != ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid admin token.")

@app.get("/")
def home():
    return FileResponse("app/static/index.html")

@app.get("/admin")
def admin_page():
    return FileResponse("app/static/admin.html")

@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME, "vector_search": retriever.ready}

@app.post("/chat")
def chat_endpoint(payload: ChatRequest):
    return chat(payload.session_id, payload.message.strip())

@app.get("/history/{session_id}")
def history_endpoint(session_id: str):
    return {"session_id": session_id, "messages": get_history(session_id, limit=100)}

@app.post("/feedback")
def feedback_endpoint(payload: FeedbackRequest):
    with get_db() as db:
        db.execute("INSERT INTO feedback(session_id, message_id, rating, comment) VALUES(?,?,?,?)",
                   (payload.session_id, payload.message_id, payload.rating, payload.comment))
    return {"status": "saved"}

@app.get("/admin/knowledge")
def list_knowledge(x_admin_token: str | None = Header(default=None)):
    verify_admin(x_admin_token)
    articles = []
    for p in Path(KB_DIR).rglob("*.md"):
        articles.append({"filename": p.name, "category": p.parent.name, "path": str(p.relative_to(KB_DIR))})
    return {"articles": articles}

@app.post("/admin/knowledge")
def add_knowledge(payload: ArticleRequest, x_admin_token: str | None = Header(default=None)):
    verify_admin(x_admin_token)
    safe_name = Path(payload.filename).name
    if not safe_name.endswith(".md"):
        safe_name += ".md"
    folder = Path(KB_DIR) / payload.category.lower().replace(" ", "_")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / safe_name
    target.write_text(f"# {payload.title}\n\n{payload.content.strip()}\n", encoding="utf-8")
    try:
        retriever.rebuild()
    except Exception:
        pass
    return {"status": "created", "path": str(target.relative_to(KB_DIR))}


@app.put("/admin/knowledge/{category}/{filename}")
def edit_knowledge(category: str, filename: str, payload: ArticleRequest, x_admin_token: str | None = Header(default=None)):
    verify_admin(x_admin_token)
    safe_category = Path(category).name.lower().replace(" ", "_")
    safe_filename = Path(filename).name
    if not safe_filename.endswith(".md"):
        safe_filename += ".md"
    target = Path(KB_DIR) / safe_category / safe_filename
    if not target.exists():
        raise HTTPException(status_code=404, detail="Knowledge article not found.")
    target.write_text(f"# {payload.title}\\n\\n{payload.content.strip()}\\n", encoding="utf-8")
    try:
        retriever.rebuild()
    except Exception:
        pass
    return {"status": "updated", "path": str(target.relative_to(KB_DIR))}

@app.get("/admin/conversations")
def admin_conversations(x_admin_token: str | None = Header(default=None)):
    verify_admin(x_admin_token)
    with get_db() as db:
        messages = [dict(r) for r in db.execute(
            "SELECT id, session_id, role, content, created_at FROM messages ORDER BY id DESC LIMIT 200"
        ).fetchall()]
        escalations = [dict(r) for r in db.execute(
            "SELECT * FROM escalations ORDER BY id DESC LIMIT 100"
        ).fetchall()]
        feedback = [dict(r) for r in db.execute(
            "SELECT * FROM feedback ORDER BY id DESC LIMIT 100"
        ).fetchall()]
    return {"messages": messages, "escalations": escalations, "feedback": feedback}
