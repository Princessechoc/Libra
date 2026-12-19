import json
from pathlib import Path
from threading import Lock

import faiss
import numpy as np

from app.ai.embeddings import EMBEDDING_DIM, embed_texts
from app.core.config import VECTOR_INDEX_DIR


class LibraVectorStore:
    """Gère le stockage et la recherche sémantique vectorielle via FAISS."""

    def __init__(self, index_dir: Path = VECTOR_INDEX_DIR):
        self.index_dir = index_dir
        self.index_path = self.index_dir / "libra.faiss"
        self.meta_path = self.index_dir / "metadata.json"
        # Verrou thread-safe pour éviter deux écritures simultanées sur le même fichier FAISS.
        self._lock = Lock()
        self.index: faiss.IndexFlatIP = faiss.IndexFlatIP(EMBEDDING_DIM)
        self.metadata: list[dict] = []
        self._load()

    def _load(self) -> None:
        """Recharge l'index FAISS et les métadonnées depuis le disque au démarrage."""
        if self.index_path.exists() and self.meta_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            self.metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))

    def _save(self) -> None:
        """Sauvegarde l'index vectoriel et les métadonnées associées sur disque."""
        self.index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        self.meta_path.write_text(
            json.dumps(self.metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add_chunks(self, chunks: list[dict]) -> int:
        """
        Vectorise une liste de fragments (chunks) et les ajoute à l'index FAISS.

        Paramètres :
        - chunks : liste de dicts {text, user_id, case_id, source_id, source_name, source_type}.

        Retour :
        - Nombre de fragments ajoutés.
        """
        if not chunks:
            return 0

        texts = [c["text"] for c in chunks]
        vectors = embed_texts(texts)

        with self._lock:
            self.index.add(vectors)
            self.metadata.extend(chunks)
            self._save()

        return len(chunks)

    def has_source(self, source_id: str) -> bool:
        """Vérifie si une référence (ex. un article de la bibliothèque) est déjà indexée."""
        return any(m.get("source_id") == source_id for m in self.metadata)

    def search(
        self,
        query: str,
        user_id: int,
        top_k: int = 5,
        case_id: int | None = None,
        include_public_library: bool = True,
    ) -> list[dict]:
        """
        Recherche les `top_k` fragments les plus proches sémantiquement de la question.

        Filtrage strict de confidentialité :
        - Autorise `meta["user_id"] == user_id` (pièces de l'utilisateur connecté).
        - Autorise `meta["user_id"] == 0` uniquement pour la bibliothèque juridique publique.
        """
        if self.index.ntotal == 0:
            return []

        query_vec = embed_texts([query])
        # On interroge plus large puis on applique le filtrage de sécurité/dossier.
        candidate_k = min(self.index.ntotal, max(top_k * 6, 30))

        with self._lock:
            scores, indices = self.index.search(query_vec, candidate_k)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            meta = self.metadata[idx]
            owner_id = meta.get("user_id")

            # Cloisonnement strict : un utilisateur ne lit jamais les pièces d'un autre.
            if owner_id == 0:
                if not include_public_library:
                    continue
            elif owner_id != user_id:
                continue

            # Si un dossier précis est sélectionné, privilégier ses pièces + la bibliothèque publique.
            if case_id is not None and owner_id == user_id:
                if meta.get("case_id") not in (case_id, None):
                    continue

            results.append(
                {
                    "text": meta["text"],
                    "source_id": meta.get("source_id", ""),
                    "source_name": meta.get("source_name", "Source inconnue"),
                    "source_type": meta.get("source_type", "document"),
                    "similarity_score": float(score),
                }
            )
            if len(results) >= top_k:
                break

        return results


# Instance unique partagée par le pipeline RAG.
vector_store = LibraVectorStore()
