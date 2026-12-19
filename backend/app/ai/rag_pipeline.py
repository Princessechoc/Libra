import json

from app.ai.llm_client import generate_grounded_response
from app.ai.vector_store import vector_store
from app.core.config import LIBRARY_DIR


# Seuil minimal de similarité cosinus en dessous duquel une source est jugée non pertinente.
MIN_SIMILARITY_THRESHOLD = 0.22


def chunk_text(text: str, chunk_size: int = 550, overlap: int = 90) -> list[str]:
    """
    Découpe un long document juridique en fragments (chunks) de taille maîtrisée.
    Pourquoi un chevauchement (`overlap`) ? Pour éviter qu'une phrase importante
    ou un numéro d'article coupé entre deux blocs ne perde son contexte.

    Paramètres :
    - text : texte complet du document.
    - chunk_size : nombre maximal de caractères par fragment.
    - overlap : nombre de caractères partagés entre deux fragments consécutifs.

    Retour :
    - Liste de fragments textuels propres.
    """
    normalized = " ".join(text.split())
    if not normalized:
        return []
    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    step = max(chunk_size - overlap, 100)
    while start < len(normalized):
        end = start + chunk_size
        fragment = normalized[start:end].strip()
        if fragment:
            chunks.append(fragment)
        if end >= len(normalized):
            break
        start += step
    return chunks


def load_legal_library_items() -> list[dict]:
    """Lit les textes juridiques Mali & OHADA depuis data/bibliotheque_juridique/."""
    corpus_file = LIBRARY_DIR / "corpus_mali_ohada.json"
    if not corpus_file.exists():
        return []
    return json.loads(corpus_file.read_text(encoding="utf-8"))


def ensure_library_indexed() -> int:
    """
    Indexe dans FAISS les textes de la bibliothèque juridique Mali & OHADA
    s'ils ne sont pas encore présents (`user_id = 0` = corpus partagé).
    """
    items = load_legal_library_items()
    chunks_to_add: list[dict] = []

    for item in items:
        source_id = f"library:{item['id']}"
        if vector_store.has_source(source_id):
            continue
        full_text = f"{item['title']} ({item['reference']}). {item['content']}"
        for fragment in chunk_text(full_text):
            chunks_to_add.append(
                {
                    "text": fragment,
                    "user_id": 0,
                    "case_id": None,
                    "source_id": source_id,
                    "source_name": item["reference"],
                    "source_type": f"Bibliothèque ({item['jurisdiction']})",
                }
            )

    return vector_store.add_chunks(chunks_to_add)


def index_user_document(
    document_id: int,
    user_id: int,
    case_id: int | None,
    filename: str,
    extracted_text: str,
) -> int:
    """
    Découpe et indexe un document importé par un utilisateur dans sa partition FAISS.
    """
    fragments = chunk_text(extracted_text)
    chunks = [
        {
            "text": frag,
            "user_id": user_id,
            "case_id": case_id,
            "source_id": f"doc:{document_id}",
            "source_name": filename,
            "source_type": "Pièce du dossier",
        }
        for frag in fragments
    ]
    return vector_store.add_chunks(chunks)


def run_rag_query(
    question: str,
    user_id: int,
    case_id: int | None = None,
    conversation_history: list[dict] | None = None,
    top_k: int = 4,
) -> tuple[str, list[dict]]:
    """
    Exécute la recherche sémantique puis génère la réponse ancrée sur les sources.

    Retour :
    - Tuple (texte_reponse, liste_des_sources_citees).
    """
    ensure_library_indexed()

    raw_hits = vector_store.search(
        query=question,
        user_id=user_id,
        top_k=top_k,
        case_id=case_id,
        include_public_library=True,
    )

    # Filtre les résultats sous le seuil de pertinence pour éviter les fausses correspondances.
    relevant_hits = [h for h in raw_hits if h["similarity_score"] >= MIN_SIMILARITY_THRESHOLD]

    answer = generate_grounded_response(
        question=question,
        retrieved_chunks=relevant_hits,
        conversation_history=conversation_history,
    )

    sources = [
        {
            "source_name": h["source_name"],
            "source_type": h["source_type"],
            "excerpt": h["text"][:240] + ("..." if len(h["text"]) > 240 else ""),
            "similarity_score": round(float(h["similarity_score"]), 4),
        }
        for h in relevant_hits
    ]
    return answer, sources
