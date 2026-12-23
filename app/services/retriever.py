import os
from pathlib import Path
from typing import List, Dict
from app.config import KB_DIR, CHROMA_DIR, TOP_K
from app.services.nlp import preprocess

class KnowledgeRetriever:
    def __init__(self):
        self.collection = None
        self.client = None
        self.embedder = None
        self.ready = False
        self._initialize()

    def _initialize(self):
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            self.client = chromadb.PersistentClient(path=CHROMA_DIR)
            self.collection = self.client.get_or_create_collection("smartassist_kb")
            self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
            self.rebuild()
            self.ready = True
        except Exception as exc:
            # The app remains usable with a keyword fallback if local ML dependencies
            # are not installed or the model cannot be downloaded.
            print(f"[SmartAssist] Vector search unavailable; using keyword fallback: {exc}")
            self.ready = False

    def _read_articles(self):
        docs = []
        for path in Path(KB_DIR).rglob("*.md"):
            content = path.read_text(encoding="utf-8")
            if content.strip():
                docs.append({"id": str(path.relative_to(KB_DIR)).replace(os.sep, "_"), "text": content, "category": path.parent.name, "title": path.stem.replace("_", " ").title()})
        return docs

    def rebuild(self):
        docs = self._read_articles()
        if not docs:
            return
        if self.collection.count():
            existing = self.collection.get()
            if existing.get("ids"):
                self.collection.delete(ids=existing["ids"])
        vectors = self.embedder.encode([d["text"] for d in docs]).tolist()
        self.collection.add(
            ids=[d["id"] for d in docs],
            documents=[d["text"] for d in docs],
            embeddings=vectors,
            metadatas=[{"category": d["category"], "title": d["title"]} for d in docs]
        )

    def search(self, query: str, top_k: int = TOP_K) -> List[Dict]:
        docs = self._read_articles()
        if self.ready and self.collection and self.collection.count():
            vector = self.embedder.encode([query]).tolist()[0]
            result = self.collection.query(query_embeddings=[vector], n_results=min(top_k, self.collection.count()))
            hits = []
            for i, doc in enumerate(result["documents"][0]):
                distance = result["distances"][0][i]
                hits.append({
                    "text": doc,
                    "title": result["metadatas"][0][i].get("title", "Help article"),
                    "category": result["metadatas"][0][i].get("category", "general"),
                    "score": max(0.0, 1.0 - float(distance))
                })
            return hits
        q = set(preprocess(query).split())
        scored = []
        for d in docs:
            words = set(preprocess(d["text"]).split())
            score = len(q & words) / max(1, len(q | words))
            if score > 0:
                scored.append({"text": d["text"], "title": d["title"], "category": d["category"], "score": score})
        return sorted(scored, key=lambda x: x["score"], reverse=True)[:top_k]
