
# hashlib & re servent uniquement au secours déterministe hors-ligne.
import hashlib
import re

# numpy réalise les calculs matriciels et vectoriels rapides en C.
import numpy as np

# SentenceTransformer charge un modèle Encoder spécialisé pour produire des embeddings de phrases.
from sentence_transformers import SentenceTransformer

from app.core.config import settings


_embedding_model = None
_embedding_fallback = False
EMBEDDING_DIM = 384


def _get_embedding_model():
    """
    Charge le modèle d'embeddings multilingue (`paraphrase-multilingual-MiniLM-L12-v2`).
    Ce modèle est adapté au français juridique et produit des vecteurs de dimension 384.
    """
    global _embedding_model, _embedding_fallback
    if _embedding_model is not None or _embedding_fallback:
        return _embedding_model

    try:
        _embedding_model = SentenceTransformer(
            settings.embedding_model,
            local_files_only=not settings.auto_download_models,
        )
    except Exception:
        _embedding_fallback = True
        _embedding_model = None
    return _embedding_model


FRENCH_STOPWORDS = {
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "ou", "est", "sont",
    "dans", "pour", "par", "sur", "avec", "sans", "que", "qui", "quel", "quelle",
    "quels", "quelles", "comment", "quoi", "au", "aux", "ce", "cette", "ces",
    "il", "elle", "en", "à", "l", "d", "s", "ne", "pas", "plus", "tout", "tous",
}


def _fallback_hash_embedding(text: str, dim: int = EMBEDDING_DIM) -> np.ndarray:
    """
    Projection vectorielle locale déterministe (feature hashing sur mots significatifs
    et n-grammes de caractères) utilisée uniquement si Hugging Face est inaccessible hors-ligne.
    """
    vec = np.zeros(dim, dtype=np.float32)
    raw_tokens = re.findall(r"[a-zàâäéèêëïîôöùûüç0-9]+", text.lower())
    tokens = [tok for tok in raw_tokens if len(tok) >= 2 and tok not in FRENCH_STOPWORDS]

    # Pondération : mot complet = 2.0, trigramme de racine lexicale = 0.6.
    weighted_features: list[tuple[str, float]] = [(tok, 2.0) for tok in tokens]
    for tok in tokens:
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                weighted_features.append((tok[i : i + 3], 0.6))

    for feat, weight in weighted_features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign * weight

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec


def embed_texts(texts: list[str]) -> np.ndarray:
    """
    Convertit une liste de textes juridiques en une matrice d'embeddings normalisés (N x D).

    Paramètres :
    - texts : liste de chaînes de caractères (fragments de documents ou questions).

    Retour :
    - Tableau NumPy de forme (len(texts), dimension) en float32, normalisé L2.

    Communique avec : `vector_store.py`, `rag_pipeline.py`, `evaluation.py`.
    """
    if not texts:
        return np.zeros((0, EMBEDDING_DIM), dtype=np.float32)

    model = _get_embedding_model()
    if model is not None:
        # normalize_embeddings=True garantit que la norme ||v|| = 1 pour chaque vecteur.
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vectors, dtype=np.float32)

    # Mode secours hors-ligne : matrice construite ligne par ligne.
    return np.vstack([_fallback_hash_embedding(t) for t in texts]).astype(np.float32)


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Calcule manuellement la similarité cosinus entre deux vecteurs.
    Résultat compris entre -1 (sens opposé) et +1 (sens identique).
    """
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
