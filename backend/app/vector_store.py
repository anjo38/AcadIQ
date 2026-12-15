import json
from pathlib import Path
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .config import settings


DEFAULT_KNOWLEDGE_DOCS = [
    {
        "id": "policy-attendance-75",
        "title": "College Minimum 75% Attendance Rule",
        "category": "Policy",
        "content": (
            "Students of St. George's College Aruvithura (MG University BCA) must maintain "
            "at least 75% attendance in each semester/subject to appear for university examinations "
            "without condonation."
        ),
    },
    {
        "id": "policy-condonation",
        "title": "Attendance Condonation Policy (65% to 74%)",
        "category": "Policy",
        "content": (
            "If a student's attendance falls between 65% and 74%, condonation may be applied "
            "with valid medical certificate or official duty proof, subject to Principal and HoD approval. "
            "Below 65% leads to detention / repeat requirement."
        ),
    },
    {
        "id": "policy-internal-marks",
        "title": "BCA Internal Assessment & SGPA Grading",
        "category": "Academics",
        "content": (
            "Internal evaluation comprises internal test exams, assignments, seminar/lab performance, "
            "and attendance regularity. Maintaining >=80% attendance and >=75% internals boosts "
            "overall SGPA above 8.0."
        ),
    },
    {
        "id": "guide-linways-upgrade",
        "title": "AI AMS Performance Improvements over Legacy Portal",
        "category": "System",
        "content": (
            "Unlike legacy Linways multi-page navigation, the AI AMS provides single-screen batch "
            "attendance marking for faculty, instant sub-20ms API lookups, an automated 75% attendance "
            "predictor, Deep Learning score forecasting, Vector RAG policy search, and 1-click PDF reports."
        ),
    },
    {
        "id": "guide-study-ai",
        "title": "Study Tips for BCA Semester VI Core Subjects",
        "category": "Study Guide",
        "content": (
            "For Artificial Intelligence, focus on search algorithms (BFS, DFS, A*), propositional logic, "
            "and neural networks. For Web Programming, practice REST APIs, database CRUD, and authentication. "
            "For Cloud Computing, revise virtualization, SaaS/PaaS/IaaS, and container basics."
        ),
    },
]


class AcademicVectorStore:
    """Lightweight persistent local Vector Database using TF-IDF + SVD dense embeddings."""

    def __init__(self, index_path: Path = settings.VECTOR_INDEX_PATH) -> None:
        self.index_path = index_path
        self.documents: list[dict] = []
        self.vectorizer: TfidfVectorizer | None = None
        self.svd: TruncatedSVD | None = None
        self.vectors: np.ndarray | None = None
        self._load_or_init()

    def _load_or_init(self) -> None:
        if self.index_path.exists():
            try:
                raw = json.loads(self.index_path.read_text(encoding="utf-8"))
                self.documents = raw.get("documents", [])
            except Exception:
                self.documents = []
        if not self.documents:
            self.documents = list(DEFAULT_KNOWLEDGE_DOCS)
        self._rebuild_vectors()

    def _rebuild_vectors(self) -> None:
        corpus = [
            f"{doc['title']}. {doc['category']}. {doc['content']}"
            for doc in self.documents
        ]
        self.vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), max_features=2048
        )
        tfidf = self.vectorizer.fit_transform(corpus)
        n_components = min(32, max(2, tfidf.shape[0] - 1), tfidf.shape[1])
        if tfidf.shape[0] >= 3 and tfidf.shape[1] >= 2:
            self.svd = TruncatedSVD(n_components=n_components, random_state=42)
            dense = self.svd.fit_transform(tfidf)
            self.vectors = normalize(dense)
        else:
            self.svd = None
            self.vectors = normalize(tfidf.toarray())

        payload = {
            "dimensions": int(self.vectors.shape[1]),
            "documents": [
                {
                    **doc,
                    "embedding_preview": [round(float(x), 4) for x in self.vectors[i][:6]],
                }
                for i, doc in enumerate(self.documents)
            ],
        }
        self.index_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def upsert_document(
        self, doc_id: str, title: str, category: str, content: str
    ) -> dict:
        existing_idx = next(
            (i for i, d in enumerate(self.documents) if d["id"] == doc_id), None
        )
        entry = {
            "id": doc_id,
            "title": title,
            "category": category,
            "content": content,
        }
        if existing_idx is not None:
            self.documents[existing_idx] = entry
        else:
            self.documents.append(entry)
        self._rebuild_vectors()
        return entry

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        if not self.documents or self.vectorizer is None or self.vectors is None:
            return []
        q_tfidf = self.vectorizer.transform([query])
        if self.svd is not None:
            q_vec = normalize(self.svd.transform(q_tfidf))
        else:
            q_vec = normalize(q_tfidf.toarray())

        scores = (self.vectors @ q_vec.T).ravel()
        ranked_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for idx in ranked_indices:
            score = float(scores[idx])
            if score <= 0.01 and len(results) > 0:
                continue
            doc = self.documents[int(idx)]
            results.append(
                {
                    "id": doc["id"],
                    "title": doc["title"],
                    "category": doc["category"],
                    "content": doc["content"],
                    "similarity_score": round(score, 3),
                }
            )
        return results

    def stats(self) -> dict:
        dims = int(self.vectors.shape[1]) if self.vectors is not None else 0
        vocab = len(self.vectorizer.vocabulary_) if self.vectorizer is not None else 0
        return {
            "engine": "Local Dense Vector Index (TF-IDF + TruncatedSVD Cosine)",
            "document_count": len(self.documents),
            "embedding_dimensions": dims,
            "vocabulary_size": vocab,
            "index_file": str(self.index_path.name),
        }


vector_store = AcademicVectorStore()
