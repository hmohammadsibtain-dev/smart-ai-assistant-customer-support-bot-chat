import pytest
from app.services.nlp import preprocess, detect_intent

@pytest.mark.parametrize("text,expected", [
    ("I need a refund for my payment", "billing"),
    ("Where is my order delivery", "orders"),
    ("The app is not working", "technical"),
    ("I want to speak to a human agent", "escalation"),
    ("I am angry and frustrated", "complaint"),
    ("Hello there", "greeting"),
    ("How do I update my account email", "account"),
    ("Can I download my invoice", "billing"),
    ("Please track my package", "orders"),
    ("I have a website error", "technical"),
    ("Good morning", "greeting"),
])
def test_intent_rules(text, expected):
    assert detect_intent(text) == expected

def test_preprocess_keeps_important_term():
    assert "password" in preprocess("How do I reset my password?")

def test_preprocess_lowercases_text():
    assert preprocess("PASSWORD RESET") == "password reset"

def test_preprocess_removes_stop_words():
    result = preprocess("the account is not working")
    assert "the" not in result.split()
