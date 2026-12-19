import httpx

from app.core.config import settings


def generate_grounded_response(
    question: str,
    retrieved_chunks: list[dict],
    conversation_history: list[dict] | None = None,
) -> str:
    """
    Appelle le modèle génératif configuré avec le contexte juridique retrouvé par le RAG.

    Paramètres :
    - question : question posée par le juriste.
    - retrieved_chunks : passages pertinents trouvés par FAISS.
    - conversation_history : derniers messages pour garder le fil du dialogue.

    Retour :
    - Réponse textuelle structurée et strictement ancrée sur les sources.
    """
    # Règle absolue du cahier des charges : ne jamais inventer une référence juridique.
    if not retrieved_chunks:
        return (
            "Aucune source juridique pertinente ni pièce de dossier n'a été trouvée "
            "dans la base actuelle pour répondre avec certitude à cette question.\n\n"
            "Conseil : importez le document concerné (PDF, DOCX, TXT ou scan) dans "
            "« Mes documents » ou enrichissez la bibliothèque juridique Mali & OHADA, "
            "puis reformulez votre demande."
        )

    # Construction du contexte textuel numéroté transmis au modèle Decoder.
    context_blocks = []
    for i, chunk in enumerate(retrieved_chunks, start=1):
        context_blocks.append(
            f"[Source {i} : {chunk['source_name']} | Similarité : {chunk['similarity_score']:.2f}]\n"
            f"{chunk['text']}"
        )
    context_text = "\n\n".join(context_blocks)

    system_prompt = (
        "Tu es LIBRA, un assistant juridique expert en droit du Mali et de l'espace OHADA. "
        "Règles impératives :\n"
        "1. Appuie-toi UNIQUEMENT sur les sources fournies ci-dessous.\n"
        "2. N'invente JAMAIS un article de loi, une date ou une jurisprudence absente des sources.\n"
        "3. Si les sources sont insuffisantes, signale-le explicitement.\n"
        "4. Rappelle que LIBRA est un outil d'aide à la décision et ne rend pas de jugement.\n"
        "5. Structure ta réponse clairement avec les références exactes."
    )

    user_prompt = (
        f"CONTEXTE JURIDIQUE ET PIÈCES RETROUVÉES :\n{context_text}\n\n"
        f"QUESTION DU JURISTE :\n{question}"
    )

    provider = settings.llm_provider.lower()

    # 1. Option OpenAI (ou compatible OpenAI)
    if provider == "openai" and settings.llm_api_key:
        try:
            messages = [{"role": "system", "content": system_prompt}]
            if conversation_history:
                messages.extend(conversation_history[-4:])
            messages.append({"role": "user", "content": user_prompt})

            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={"model": settings.llm_model, "messages": messages, "temperature": 0.1},
                timeout=30.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
        except Exception as exc:
            return _build_extractive_synthesis(question, retrieved_chunks, fallback_note=str(exc))

    # 2. Option Ollama (LLM local gratuit)
    if provider == "ollama":
        try:
            resp = httpx.post(
                f"{settings.ollama_url}/api/generate",
                json={
                    "model": settings.llm_model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                },
                timeout=45.0,
            )
            resp.raise_for_status()
            return resp.json().get("response", "")
        except Exception as exc:
            return _build_extractive_synthesis(question, retrieved_chunks, fallback_note=str(exc))

    # 3. Mode par défaut (`extractive_rag`) : synthèse fidèle 100 % vérifiable hors-ligne
    return _build_extractive_synthesis(question, retrieved_chunks)


def _build_extractive_synthesis(
    question: str,
    retrieved_chunks: list[dict],
    fallback_note: str | None = None,
) -> str:
    """
    Génère une réponse structurée à partir des passages retrouvés par le RAG
    lorsque aucun LLM externe n'est branché. Garantit zéro hallucination juridique.
    """
    lines = [
        f"Voici les éléments juridiques vérifiés pour votre demande (« {question[:90]} ») :",
        "",
    ]

    for idx, chunk in enumerate(retrieved_chunks[:4], start=1):
        score_pct = int(round(chunk["similarity_score"] * 100))
        lines.append(f"• Source {idx} — {chunk['source_name']} (pertinence {score_pct}%) :")
        lines.append(f"  {chunk['text'].strip()}")
        lines.append("")

    if fallback_note:
        lines.append(
            f"[Note technique : le modèle génératif externe n'a pas répondu ({fallback_note}); "
            "LIBRA affiche directement les passages vérifiés.]"
        )

    lines.append(
        "Rappel déontologique : cette synthèse s'appuie exclusivement sur les documents "
        "et textes indexés dans LIBRA et doit être validée par le professionnel du droit."
    )
    return "\n".join(lines)
