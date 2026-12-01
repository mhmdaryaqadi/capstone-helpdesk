"""Modul Retrieval-Augmented Generation (RAG) berbasis Knowledge Base SOP."""

import json
import math
from pathlib import Path
from typing import Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.schemas import RetrievedSOP

DEFAULT_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "sop_knowledge_base.json"


def _cosine_vec(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class SOPRetriever:
    """Mengambil dokumen SOP paling relevan menggunakan Gemini Embeddings dengan fallback TF-IDF."""

    def __init__(self, kb_path: Path = DEFAULT_KB_PATH) -> None:
        self.kb_path = kb_path
        with open(self.kb_path, "r", encoding="utf-8") as f:
            self.documents: List[Dict] = json.load(f)

        self._corpus_texts = [
            f"{doc['id']} {doc['judul']} {doc['kategori']} {doc['isi']}"
            for doc in self.documents
        ]
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        self._tfidf_matrix = self._vectorizer.fit_transform(self._corpus_texts)
        self._doc_embeddings: Optional[List[List[float]]] = None
        self._embedding_client_id: Optional[int] = None

    def _ensure_gemini_embeddings(self, client) -> bool:
        """Menghitung embedding dokumen sekali per sesi menggunakan gemini-embedding-001."""
        if client is None:
            return False
        if self._doc_embeddings is not None and self._embedding_client_id == id(client):
            return True
        try:
            resp = client.models.embed_content(
                model="gemini-embedding-001",
                contents=self._corpus_texts,
            )
            self._doc_embeddings = [emb.values for emb in resp.embeddings]
            self._embedding_client_id = id(client)
            return True
        except Exception:
            return False

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_score: float = 0.0,
        client=None,
        kategori_hint: Optional[str] = None,
    ) -> List[RetrievedSOP]:
        """Mengembalikan daftar SOP paling relevan beserta skor kemiripannya."""
        scores: List[float] = []

        if client is not None and self._ensure_gemini_embeddings(client):
            try:
                q_resp = client.models.embed_content(
                    model="gemini-embedding-001",
                    contents=query,
                )
                q_vec = q_resp.embeddings[0].values
                scores = [_cosine_vec(q_vec, d_vec) for d_vec in self._doc_embeddings or []]
            except Exception:
                scores = []

        if not scores:
            q_tfidf = self._vectorizer.transform([query])
            sim = cosine_similarity(q_tfidf, self._tfidf_matrix).flatten()
            scores = [float(s) for s in sim]

        # Beri sedikit boost jika kategori dari tahap triase cocok dengan kategori SOP
        ranked = []
        for idx, doc in enumerate(self.documents):
            score = scores[idx]
            if kategori_hint and doc["kategori"] == kategori_hint and score > 0.05:
                score = min(1.0, score + 0.08)
            if score >= min_score:
                ranked.append(
                    RetrievedSOP(
                        id=doc["id"],
                        judul=doc["judul"],
                        kategori=doc["kategori"],
                        isi=doc["isi"],
                        sla_jam=doc["sla_jam"],
                        unit_penanggung_jawab=doc["unit_penanggung_jawab"],
                        skor_relevansi=round(score, 4),
                    )
                )

        ranked.sort(key=lambda item: item.skor_relevansi, reverse=True)
        return ranked[:top_k]
