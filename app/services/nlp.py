import re

try:
    import spacy
    try:
        NLP = spacy.load("en_core_web_sm")
    except OSError:
        NLP = spacy.blank("en")
except Exception:
    NLP = None

STOP_WORDS = {"the", "a", "an", "is", "are", "was", "were", "to", "of", "in", "on", "for", "and", "or", "my", "i", "you", "it"}

def preprocess(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9\s']", " ", text.lower())
    if NLP:
        doc = NLP(text)
        tokens = []
        for token in doc:
            if token.is_alpha and not token.is_stop:
                lemma = token.lemma_.strip() if token.lemma_ and token.lemma_ != "-PRON-" else token.text
                tokens.append(lemma or token.text)
        if tokens:
            return " ".join(tokens)
    return " ".join(w for w in text.split() if w not in STOP_WORDS)

def detect_intent(text: str) -> str:
    t = text.lower()
    if any(x in t for x in ["hello", "hi", "hey", "good morning", "good evening"]):
        return "greeting"
    if any(x in t for x in ["angry", "frustrated", "unacceptable", "terrible", "not happy", "complaint", "worst"]):
        return "complaint"
    if any(x in t for x in ["human", "agent", "person", "representative", "call me", "speak to"]):
        return "escalation"
    if any(x in t for x in ["error", "bug", "not working", "crash", "login", "password", "technical"]):
        return "technical"
    if any(x in t for x in ["refund", "payment", "invoice", "charged", "bill", "billing"]):
        return "billing"
    if any(x in t for x in ["order", "delivery", "shipment", "tracking", "package"]):
        return "orders"
    if any(x in t for x in ["account", "profile", "email", "username"]):
        return "account"
    return "general"
