from app.ai.nlp_extractor import analyze_document_nlp


def build_structured_legal_analysis(
    query_text: str,
    case_documents_text: str,
    retrieved_sources: list[dict],
) -> dict:
    """
    Construit l'analyse juridique structurée à partir de la situation décrite,
    des pièces du dossier et des sources juridiques Mali/OHADA retrouvées par le RAG.

    Paramètres :
    - query_text : exposé de la situation ou question de l'utilisateur.
    - case_documents_text : texte cumulé des documents liés au dossier.
    - retrieved_sources : sources vérifiées renvoyées par `run_rag_query()`.

    Retour :
    - Dictionnaire conforme au schéma frontend `StructuredLegalAnalysis`.
    """
    combined = f"{query_text}\n{case_documents_text}".strip()
    lowered = combined.lower()
    nlp_info = analyze_document_nlp(combined)

    # 1. Identification de la nature du litige et qualification juridique
    if any(k in lowered for k in ["licenciement", "salaire", "employeur", "travail", "faute lourde"]):
        dispute_nature = "Litige social / Droit du travail (rupture du contrat de travail)"
        qualification = (
            "Contentieux individuel du travail relevant de la compétence du Tribunal du Travail "
            "(appréciation de la légitimité du motif et de la régularité de la procédure disciplinaire)."
        )
        questions = [
            "Le motif invoqué constitue-t-il une cause réelle et sérieuse ou une faute lourde caractérisée ?",
            "La procédure préalable et les droits de la défense du salarié ont-ils été respectés ?",
            "Quelles indemnités (préavis, licenciement, dommages-intérêts) sont dues ou contestables ?",
        ]
    elif any(k in lowered for k in ["bail", "loyer", "expulsion", "local commercial", "audcg"]):
        dispute_nature = "Litige commercial — Bail à usage professionnel (espace OHADA)"
        qualification = (
            "Contentieux commercial soumis à l'Acte uniforme portant sur le droit commercial "
            "général (AUDCG), notamment quant au congé, au renouvellement ou à l'indemnité d'éviction."
        )
        questions = [
            "Le preneur remplit-il la condition d'exploitation minimale de deux ans pour le droit au renouvellement ?",
            "Le congé ou la mise en demeure a-t-il respecté les formes et délais d'acte extrajudiciaire ?",
        ]
    elif any(k in lowered for k in ["injonction", "créance", "facture", "impayé", "recouvrement", "aupsrve"]):
        dispute_nature = "Recouvrement de créance commerciale ou civile (OHADA)"
        qualification = (
            "Action en recouvrement potentiellement éligible à la procédure simplifiée "
            "d'injonction de payer (AUPSRVE) si la créance est certaine, liquide et exigible."
        )
        questions = [
            "La créance est-elle certaine, liquide et exigible et d'origine contractuelle ou cambiaire ?",
            "Les délais de prescription (5 ans en matière commerciale - AUDCG art. 16) sont-ils respectés ?",
            "Une opposition a-t-elle été formée dans les 15 jours suivant la signification ?",
        ]
    else:
        dispute_nature = "Analyse juridique générale (sous réserve de pièces complémentaires)"
        qualification = (
            "Qualification provisoire fondée sur les éléments transmis ; une vérification "
            "contractuelle ou statutaire complémentaire reste nécessaire."
        )
        questions = [
            "Quelle est la juridiction matériellement et territorialement compétente ?",
            "Les faits allégués sont-ils étayés par des pièces probantes recevables ?",
        ]

    # 2. Textes applicables issus UNIQUEMENT des sources vérifiées par le RAG
    applicable_texts = [s["source_name"] for s in retrieved_sources]
    if not applicable_texts:
        applicable_texts = [
            "Aucune disposition légale indexée ne correspond directement ; veuillez importer les textes ou pièces applicables."
        ]

    # 3. Détection des insuffisances de preuve, contradictions et risques
    risks: list[dict] = []
    missing_info: list[str] = []
    contradictions: list[str] = []

    if not nlp_info["dates"]:
        missing_info.append("Aucune date précise détectée (impossible de vérifier les délais de prescription ou de recours).")
        risks.append(
            {
                "category": "Risque procédural (délais)",
                "description": "Absence de repères chronologiques précis dans les éléments soumis.",
                "justification": "Sans date certaine de fait générateur ou de signification, la forclusion ou la prescription ne peut être écartée.",
                "gravity": "Élevé",
            }
        )

    if not case_documents_text.strip():
        missing_info.append("Aucune pièce justificative importée dans ce dossier (analyse basée uniquement sur le récit).")
        risks.append(
            {
                "category": "Insuffisance de preuve",
                "description": "Prétentions non encore appuyées par des pièces écrites annexées.",
                "justification": "En vertu des règles de charge de la preuve (CPCCS du Mali), chaque partie doit prouver les faits qu'elle allègue.",
                "gravity": "Élevé",
            }
        )

    if not nlp_info["amounts"] and ("créance" in lowered or "impayé" in lowered or "indemnité" in lowered):
        missing_info.append("Montant exact de la créance ou du préjudice non chiffré.")
        risks.append(
            {
                "category": "Risque de fond (liquidité)",
                "description": "Créance insuffisamment chiffrée pour une procédure d'injonction de payer.",
                "justification": "L'AUPSRVE exige une créance liquide (montant déterminé dans son quantum).",
                "gravity": "Moyen",
            }
        )

    if "sans entretien" in lowered or "sans préavis" in lowered or "non signifié" in lowered:
        risks.append(
            {
                "category": "Irrégularité procédurale",
                "description": "Indice de non-respect du contradictoire, d'un préavis ou d'une formalité préalable.",
                "justification": "Une irrégularité de forme ou de procédure expose l'acte à la nullité ou à la condamnation pour rupture abusive.",
                "gravity": "Élevé",
            }
        )

    if "contradic" in lowered or ("payé" in lowered and "impayé" in lowered):
        contradictions.append("Mention simultanée d'éléments de paiement et d'impayé à clarifier dans les pièces comptables.")
        risks.append(
            {
                "category": "Contradiction factuelle",
                "description": "Divergence relevée sur l'état effectif du règlement.",
                "justification": "Toute incohérence dans les écritures fragilise la crédibilité probatoire devant le juge.",
                "gravity": "Moyen",
            }
        )

    # Point de vigilance systématique sur l'articulation Mali / OHADA
    risks.append(
        {
            "category": "Point de vigilance (Hiérarchie des normes)",
            "description": "Vérifier la primauté d'un Acte uniforme OHADA sur toute règle nationale antérieure ou contraire.",
            "justification": "Article 10 du Traité OHADA : les Actes uniformes sont d'application directe au Mali.",
            "gravity": "Faible",
        }
    )

    # 4. Arguments pour / contre
    arguments_for = [
        "Existence potentielle d'un fondement textuel identifié dans les sources récupérées."
        if retrieved_sources
        else "Possibilité de structurer la demande dès réception des pièces contractuelles.",
        f"Éléments factuels repérés (parties : {', '.join(nlp_info['parties_and_orgs']) or 'à préciser'}).",
    ]
    arguments_against = [
        "Risque de rejet si les pièces probantes ou dates exactes ne sont pas produites (charge de la preuve).",
        "Exception de prescription, d'incompétence ou de nullité procédurale susceptible d'être soulevée par la partie adverse.",
    ]

    # 5. Recommandations opérationnelles sourcées
    top_source = applicable_texts[0]
    recommendations = [
        {
            "title": "Sécuriser le dossier probatoire",
            "action": "Collecter et importer les contrats signés, mises en demeure, décomptes chiffrés et actes de signification datés.",
            "legal_basis": "CPCCS du Mali (charge de la preuve) / Pièces justificatives exigées",
        },
        {
            "title": "Vérifier les conditions et délais légaux",
            "action": "Contrôler les délais de prescription, de préavis ou d'opposition applicables avant toute saisine.",
            "legal_basis": top_source,
        },
        {
            "title": "Préparer la stratégie contradictoire",
            "action": "Anticiper les moyens de défense adverses listés dans les arguments défavorables et documenter chaque réponse.",
            "legal_basis": "Principe du contradictoire et droits de la défense",
        },
    ]

    facts_vs_law = (
        f"Comparaison effectuée entre l'exposé ({len(query_text)} car.) et "
        f"{len(retrieved_sources)} source(s) retrouvée(s) par recherche sémantique. "
        f"Entités extraites : {len(nlp_info['dates'])} date(s), {len(nlp_info['amounts'])} montant(s), "
        f"{len(nlp_info['legal_references'])} référence(s) légale(s)."
    )

    return {
        "dispute_nature": dispute_nature,
        "legal_qualification": qualification,
        "legal_questions": questions,
        "applicable_texts": applicable_texts,
        "facts_vs_law": facts_vs_law,
        "arguments_for": arguments_for,
        "arguments_against": arguments_against,
        "risks": risks,
        "recommendations": recommendations,
        "missing_information": missing_info,
        "contradictions": contradictions,
    }
