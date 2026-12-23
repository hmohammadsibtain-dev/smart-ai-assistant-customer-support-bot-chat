# SmartAssist Architecture

```text
Customer browser
   |
   v
HTML / CSS / JavaScript chat interface
   |
   v
FastAPI POST /chat
   |
   +--> NLP preprocessing + intent rules
   |
   +--> Sentence Transformer embedding
   |        |
   |        v
   |     ChromaDB similarity search <--- Markdown knowledge base (30+ articles)
   |
   +--> Recent conversation window <--- SQLite messages
   |
   v
LLM response generation (OpenAI / Gemini) or grounded local fallback
   |
   +--> Confidence / frustration / explicit handoff checks
   |        |
   |        v
   |     SQLite escalation record
   |
   v
Response + source titles + escalation flag
```

Admin APIs provide knowledge article creation and read access to conversation, feedback, and escalation records. Feedback is stored in SQLite.
