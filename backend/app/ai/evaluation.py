
from app.ai.rag_pipeline import MIN_SIMILARITY_THRESHOLD, ensure_library_indexed, run_rag_query
from app.ai.vector_store import vector_store


# Jeu de test juridique Mali & OHADA avec la source attendue pour chaque question.
EVALUATION_BENCHMARK = [
    {
        "question": "Quelles sont les conditions d'une injonction de payer et le délai d'opposition en droit OHADA ?",
        "expected_source_id": "library:ohada-aupsrve-injonction",
        "expected_source_label": "AUPSRVE, Articles 1 à 18",
    },
    {
        "question": "Quelle est la durée de prescription commerciale entre commerçants selon l'AUDCG ?",
        "expected_source_id": "library:ohada-audcg-prescription",
        "expected_source_label": "AUDCG, Article 16",
    },
    {
        "question": "Comment s'applique le droit au renouvellement d'un bail à usage professionnel ?",
        "expected_source_id": "library:ohada-audcg-bail",
        "expected_source_label": "AUDCG, Articles 101 à 134",
    },
    {
        "question": "Que dit la loi malienne sur les droits de la défense lors d'un licenciement ?",
        "expected_source_id": "library:mali-travail-licenciement",
        "expected_source_label": "Code du Travail du Mali",
    },
    {
        "question": "Quel texte prime en cas de conflit entre une loi nationale malienne et un Acte uniforme OHADA ?",
        "expected_source_id": "library:ohada-traite-art10",
        "expected_source_label": "Traité OHADA, Article 10",
    },
]


def evaluate_rag_system(top_k: int = 3) -> dict:
    """
    Exécute le benchmark d'évaluation sur l'index vectoriel et le pipeline RAG.

    Retour :
    - Dictionnaire contenant `recall_at_3`, `mrr`, `grounded_rate`,
      `hallucination_rate` et le détail par question.
    """
    ensure_library_indexed()

    hits_at_k = 0
    reciprocal_ranks: list[float] = []
    grounded_count = 0
    ungrounded_count = 0
    details: list[dict] = []

    for case in EVALUATION_BENCHMARK:
        results = vector_store.search(
            query=case["question"],
            user_id=0,
            top_k=top_k,
            include_public_library=True,
        )

        # Recherche du rang de la source attendue parmi les résultats retournés.
        found_rank = None
        for rank, res in enumerate(results, start=1):
            if res["source_id"] == case["expected_source_id"]:
                found_rank = rank
                break

        found_in_top_k = found_rank is not None
        if found_in_top_k:
            hits_at_k += 1
            reciprocal_ranks.append(1.0 / found_rank)
        else:
            reciprocal_ranks.append(0.0)

        # Vérification de l'ancrage de la réponse générée par le RAG.
        _, cited_sources = run_rag_query(
            question=case["question"],
            user_id=0,
            top_k=top_k,
        )
        top_score = results[0]["similarity_score"] if results else 0.0
        is_grounded = len(cited_sources) > 0 and top_score >= MIN_SIMILARITY_THRESHOLD
        if is_grounded:
            grounded_count += 1
        else:
            ungrounded_count += 1

        details.append(
            {
                "question": case["question"],
                "expected_source": case["expected_source_label"],
                "found_in_top_k": found_in_top_k,
                "top_score": round(float(top_score), 4),
            }
        )

    total = len(EVALUATION_BENCHMARK)
    return {
        "recall_at_3": round(hits_at_k / total, 4),
        "mrr": round(sum(reciprocal_ranks) / total, 4),
        "grounded_rate": round(grounded_count / total, 4),
        "hallucination_rate": round(ungrounded_count / total, 4),
        "details": details,
    }
