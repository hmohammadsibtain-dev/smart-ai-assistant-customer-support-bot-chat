from app.database import get_db
from app.services.nlp import detect_intent
from app.services.generator import generate_answer
from app.services.retriever import KnowledgeRetriever
from app.config import SIMILARITY_THRESHOLD, MEMORY_WINDOW

retriever = KnowledgeRetriever()

FRUSTRATION_WORDS = {"angry", "frustrated", "furious", "unacceptable", "terrible", "worst", "useless"}

def get_history(session_id: str, limit: int = MEMORY_WINDOW):
    with get_db() as db:
        rows = db.execute(
            "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
            (session_id, limit)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]

def save_message(session_id: str, role: str, content: str):
    with get_db() as db:
        cur = db.execute("INSERT INTO messages(session_id, role, content) VALUES(?,?,?)",
                         (session_id, role, content))
        return cur.lastrowid

def create_escalation(session_id: str, message: str, reason: str):
    with get_db() as db:
        db.execute("INSERT INTO escalations(session_id, user_message, reason) VALUES(?,?,?)",
                   (session_id, message, reason))

INTENT_EXAMPLES = {
    "account": "account profile sign in login password email username registration",
    "billing": "billing payment refund invoice charge subscription payment method",
    "orders": "order delivery shipment tracking package return cancellation",
    "technical": "technical issue error bug app website not loading upload failure",
    "complaint": "complaint unhappy frustrated angry poor service",
    "escalation": "talk to a human agent representative support person",
    "greeting": "hello hi good morning greetings",
}

def classify_intent(message: str) -> str:
    rule_intent = detect_intent(message)
    if rule_intent != "general" or not retriever.ready:
        return rule_intent
    try:
        import numpy as np
        labels = list(INTENT_EXAMPLES.keys())
        vectors = retriever.embedder.encode([message] + [INTENT_EXAMPLES[k] for k in labels], normalize_embeddings=True)
        similarities = np.dot(vectors[1:], vectors[0])
        best_index = int(np.argmax(similarities))
        if float(similarities[best_index]) >= 0.34:
            return labels[best_index]
    except Exception:
        pass
    return "general"

def chat(session_id: str, message: str):
    intent = classify_intent(message)
    history = get_history(session_id)
    hits = retriever.search(message)
    best_score = hits[0]["score"] if hits else 0.0
    frustrated = any(w in message.lower() for w in FRUSTRATION_WORDS)
    explicit_handoff = intent == "escalation"
    low_confidence = best_score < SIMILARITY_THRESHOLD
    should_escalate = explicit_handoff or frustrated or low_confidence
    reason = ("User requested a human agent" if explicit_handoff else
              "Possible customer frustration detected" if frustrated else
              "Low knowledge-base match confidence" if low_confidence else "")
    context = "\n\n".join(h["text"] for h in hits)
    answer = generate_answer(message, context, history)
    if should_escalate:
        create_escalation(session_id, message, reason)
        answer += "\n\nI have flagged this conversation for human support. A support representative should review it."
    user_id = save_message(session_id, "user", message)
    assistant_id = save_message(session_id, "assistant", answer)
    return {
        "session_id": session_id, "answer": answer, "intent": intent,
        "sources": [{"title": h["title"], "category": h["category"], "score": round(h["score"], 3)} for h in hits],
        "escalated": should_escalate, "escalation_reason": reason,
        "message_id": assistant_id
    }
