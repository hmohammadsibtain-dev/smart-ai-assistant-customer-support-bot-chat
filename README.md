# SmartAssist — AI-Powered Customer Support Chatbot

A Windows- and VS Code-friendly implementation of the supplied Code A Nova project brief. It includes a FastAPI backend, browser chat UI, markdown knowledge base (30+ articles), RAG retrieval with Sentence Transformers + ChromaDB, NLP preprocessing and intent routing, optional OpenAI/Gemini generation, SQLite conversation memory, escalation, admin knowledge management, feedback API, tests, and Docker support.

## 1. Requirements

- Windows 10/11 (64-bit)
- Python 3.11 (recommended)
- VS Code with the Python extension
- Internet connection for first-time Python package/model downloads
- Optional: OpenAI or Gemini API key. The project runs without a key using a local knowledge-grounded answer mode.

> The project brief specifies Python 3.11+, spaCy, Sentence Transformers (`all-MiniLM-L6-v2`), ChromaDB/FAISS, FastAPI, SQLite, pytest/mock, and Docker + Render/Railway. This project uses the listed choices.

## 2. Open in VS Code

1. Extract `SmartAssist_Project.zip` to a folder such as `C:\Projects\SmartAssist_Project`.
2. Open VS Code → **File → Open Folder** → select `SmartAssist_Project`.
3. Open **Terminal → New Terminal**. Make sure the terminal is PowerShell and the current directory is the project folder.
4. Check Python:

   ```powershell
   py --version
   ```

   It should report Python 3.11.x. If `py` is not recognized, install Python 3.11 from https://www.python.org/downloads/windows/ and select **Add python.exe to PATH** during installation.

## 3. Create and activate a virtual environment

Run these commands in the VS Code PowerShell terminal:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell blocks activation, run this once in the same terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

You should see `(.venv)` at the start of the terminal prompt.

## 4. Install dependencies

```powershell
pip install -r requirements.txt
```

Install the small English spaCy model (the app has a fallback if this download is unavailable):

```powershell
python -m spacy download en_core_web_sm
```

The first run downloads the `all-MiniLM-L6-v2` embedding model. This may take a few minutes. ChromaDB stores its local index in `chroma_db/`.

If Windows reports a package/build error, first update pip and retry:

```powershell
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

## 5. Configure the LLM (optional)

1. Copy `.env.example` to a new file named `.env` in the project root.
2. For no-key/local mode, keep `LLM_PROVIDER=none`.
3. To use OpenAI, set:

   ```env
   LLM_PROVIDER=openai
   OPENAI_API_KEY=your_api_key_here
   OPENAI_MODEL=gpt-4o-mini
   ```

   Or use Gemini:

   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   ```

4. Save `.env` and restart the server. Never upload `.env` or API keys to GitHub. `.gitignore` already excludes `.env`.

The no-key mode responds from retrieved FAQ content. LLM mode uses retrieved knowledge as context and instructs the model not to invent unsupported support policies.

## 6. Run the project

In the activated VS Code terminal:

```powershell
uvicorn app.main:app --reload
```

Open these URLs in your browser:

- Customer chat: http://127.0.0.1:8000
- Admin panel: http://127.0.0.1:8000/admin
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

Keep the terminal running while using the website. Press `Ctrl + C` to stop the server.

## 7. Admin panel

1. Open `http://127.0.0.1:8000/admin`.
2. Enter the `ADMIN_TOKEN` value from `.env` (default in the example is `change-this-admin-token`; change it before deployment).
3. Click **Load dashboard** to see articles, recent conversations, and escalation records.
4. Use the article form to add a Markdown knowledge-base article. Save it under a category such as `account`, `billing`, `technical`, or `orders`.

The admin endpoints require the `X-Admin-Token` header. Article editing is available through `PUT /admin/knowledge/{category}/{filename}`. For a public deployment, set a strong secret token and add proper authentication before exposing the admin page to the internet.

## 8. Features implemented

| Requirement in project brief | Included implementation |
|---|---|
| FastAPI `/chat` | `POST /chat` |
| Knowledge base with 30+ Markdown FAQs | `knowledge_base/` |
| spaCy preprocessing | `app/services/nlp.py` |
| Sentence Transformer embeddings | `all-MiniLM-L6-v2` |
| ChromaDB vector storage and similarity search | `app/services/retriever.py` |
| RAG context retrieval | Retriever + generator |
| OpenAI or Gemini API | Optional provider in `.env` |
| Intent classification | Rule-based routing plus embedding-similarity routing when the embedding model is available |
| Conversation history and sliding window | SQLite in `database.py` and `support.py` |
| Escalation | Explicit agent request, frustration terms, or low retrieval confidence |
| Web chat UI and typing indicator | `app/static/` |
| Admin knowledge management | Add/list/edit knowledge articles through `/admin/knowledge` endpoints and Admin page |
| Feedback | Chat UI thumbs-up/down controls and `POST /feedback` (`helpful` / `not_helpful`) |
| Conversation logs and escalation view | Admin dashboard |
| Evaluation and tests | `tests/` and `docs/EVALUATION.md` |
| Docker | `Dockerfile` |
| Deployment configuration | `render.yaml` |

### API endpoints

- `POST /chat` — body: `{"session_id":"demo-001","message":"How do I reset my password?"}`
- `GET /history/{session_id}` — returns session messages
- `POST /feedback` — body: `{"session_id":"demo-001","message_id":2,"rating":"helpful","comment":"Clear answer"}`
- `GET /admin/knowledge` — admin token required
- `POST /admin/knowledge` — admin token required
- `GET /admin/conversations` — admin token required
- `GET /health` — health status

## 9. Run tests

Start with:

```powershell
pytest -q
```

The suite contains more than 15 unit/API test cases (including parameterized intent cases) and mocks the chat pipeline where needed, so it does not need a paid LLM API. The first-time test/import can still initialize the local retrieval service; if model download is not possible, the built-in keyword retrieval fallback keeps the app available.

## 10. GitHub upload

From the project folder in VS Code terminal:

```powershell
git init
git add .
git commit -m "Initial SmartAssist project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Create an empty repository on GitHub first, then replace the URL above with your repository URL. If Git asks you to sign in, complete the browser authentication prompt. Do not commit `.env`, `.venv`, `chroma_db/`, or private API keys.

## 11. Docker (optional)

Install Docker Desktop, then run:

```powershell
docker build -t smartassist .
docker run -p 8000:8000 --env-file .env smartassist
```

Open http://127.0.0.1:8000. For persistent production data, attach a persistent volume for `/app/data` and `/app/chroma_db`.

## 12. Deployment notes

`render.yaml` is a starter Render configuration. Push the repository to GitHub, create a new Web Service in Render, connect the repository, and set environment variables (`ADMIN_TOKEN`, plus optional LLM provider and API key) in the Render dashboard. Add a persistent disk for `/app/data` and `/app/chroma_db` if you need SQLite conversations and the Chroma index to survive redeployments. Never commit secrets.

The supplied brief asks for a deployed URL; deployment requires your own hosting account and any required API credentials, so this ZIP cannot create the public URL automatically.

## 13. 15-Day Milestone Plan

This plan follows the day-by-day schedule in the supplied Code A Nova project brief (PDF, page 3).

| Day | Goals & Tasks |
|---|---|
| **Day 1** | Project setup, FastAPI skeleton, basic chat endpoint, simple echo response |
| **Day 2** | Knowledge base creation — 30+ FAQ articles in Markdown, organized by category |
| **Day 3** | Text preprocessing — spaCy tokenization, lemmatization, stop word removal |
| **Day 4** | Embedding pipeline — Sentence Transformers encoding, ChromaDB vector storage |
| **Day 5** | RAG retrieval — similarity search, top-K results, relevance scoring |
| **Day 6** | LLM integration — OpenAI/Gemini API, prompt engineering, response generation |
| **Day 7** | Intent classification — rule-based + embedding similarity for intent routing |
| **Day 8** | Conversation memory — SQLite storage, sliding-window context, session management |
| **Day 9** | Escalation logic — confidence thresholds, sentiment analysis, human handoff trigger |
| **Day 10** | Web UI — chat interface (HTML/CSS/JS), message bubbles, typing indicators |
| **Day 11** | Admin panel — add/edit knowledge-base articles, view conversation logs |
| **Day 12** | Feedback system — user can rate responses (helpful/not helpful), stored for analysis |
| **Day 13** | Evaluation metrics — response relevance, intent accuracy, escalation appropriateness |
| **Day 14** | Testing — 15+ test cases (unit + integration), edge cases, API mocking |
| **Day 15** | Docker containerization, deploy, prepare demo with sample conversations |

### Suggested daily evidence for your internship submission

- Days 1–5: screenshots of FastAPI running, FAQ folder, preprocessing, vector index, and retrieved sources.
- Days 6–9: screenshots of configured LLM mode (hide API key), intent outputs, saved chat history, and escalation record.
- Days 10–12: chat UI, admin panel, and feedback API response.
- Days 13–14: evaluation report and passing test output.
- Day 15: Docker build/run proof, deployed URL (if hosted), GitHub repository, and 5-minute demo.

## 14. Evaluation rubric from the brief

| Criteria | Weight |
|---|---:|
| AI/NLP implementation | 25% |
| Response quality | 20% |
| System architecture | 15% |
| Feature completeness | 20% |
| Testing & evaluation | 10% |
| Presentation | 10% |
| **Total** | **100%** |

## 15. Important constraints

- LLM API costs should remain within free-tier limits; use caching for repeated questions before a production deployment.
- Knowledge-base articles are Markdown and can be updated through the admin API without redeploying the app.
- A small in-process response cache reduces repeated provider calls. The brief targets response latency under 5 seconds for 90% of queries. Actual performance depends on hardware, first-time model loading, hosting, and LLM provider; measure it in your evaluation.
- The app treats user input as untrusted and uses a restrictive grounded-answer system prompt. This is a baseline prompt-injection mitigation, not a complete security guarantee.
- This is an internship/demo implementation. Add production-grade authentication, rate limiting, monitoring, privacy controls, and a human-agent workflow before real customer deployment.

## 16. Project structure

```text
SmartAssist_Project/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── services/
│   │   ├── nlp.py
│   │   ├── retriever.py
│   │   ├── generator.py
│   │   └── support.py
│   └── static/
│       ├── index.html
│       ├── admin.html
│       ├── chat.js
│       ├── admin.js
│       └── style.css
├── knowledge_base/       # 30+ Markdown FAQ articles
├── tests/
├── docs/
├── data/
├── requirements.txt
├── Dockerfile
├── render.yaml
└── README.md
```

## 17. Troubleshooting

- **`py` is not recognized:** install Python 3.11 and enable PATH, then reopen VS Code.
- **Activation is blocked:** use the `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` command above.
- **Port 8000 is busy:** run `uvicorn app.main:app --reload --port 8001` and open port 8001.
- **Vector model download fails:** the app attempts keyword-based retrieval fallback; reconnect to the internet and restart to try embeddings again.
- **No LLM answer:** check `.env`, provider spelling, API key, model access, and restart Uvicorn. Without a configured key, local knowledge-based mode is expected.
- **Admin returns 401:** enter the exact `ADMIN_TOKEN` from `.env`.
- **Git push rejected:** check the GitHub remote using `git remote -v` and ensure the signed-in GitHub account has access to the repository.
