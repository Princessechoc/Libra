# re permet d'écrire des motifs linguistiques précis pour repérer dates, montants et lois.
import re


def _unique_preserve_order(items: list[str], limit: int = 12) -> list[str]:
    """Supprime les doublons tout en conservant l'ordre d'apparition dans le document."""
    seen: set[str] = set()
    cleaned: list[str] = []
    for item in items:
        norm = " ".join(item.split()).strip(" ,.;:")
        if norm and norm.lower() not in seen:
            seen.add(norm.lower())
            cleaned.append(norm)
        if len(cleaned) >= limit:
            break
    return cleaned


def extract_dates(text: str) -> list[str]:
    """Repère les dates au format numérique (12/05/2025) ou littéral (12 mai 2025)."""
    months = (
        "janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|"
        "septembre|octobre|novembre|décembre|decembre"
    )
    pattern = rf"\b(?:\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{2,4}}|\d{{1,2}}(?:er)?\s+(?:{months})\s+\d{{4}})\b"
    return _unique_preserve_order(re.findall(pattern, text, flags=re.IGNORECASE))


def extract_amounts(text: str) -> list[str]:
    """Repère les sommes d'argent mentionnées dans le texte (FCFA, XOF, EUR, USD)."""
    pattern = r"\b\d{1,3}(?:[\s.,]\d{3})*(?:[.,]\d+)?\s*(?:FCFA|F\s*CFA|XOF|CFA|EUR|€|USD|\$|francs\s+CFA)\b"
    return _unique_preserve_order(re.findall(pattern, text, flags=re.IGNORECASE))


def extract_legal_references(text: str) -> list[str]:
    """Repère les articles de loi, codes nationaux maliens et Actes uniformes OHADA."""
    patterns = [
        r"\b(?:article|art\.?)\s+\d+(?:er|ème|e)?(?:\s+(?:à|et)\s+\d+)?(?:\s+(?:de\s+l['’]|du|des)\s+[A-ZÉÈÀÂÊÎÔÛÇ][A-Za-zÀ-ÿ0-9\s’'-]{2,45})?",
        r"\b(?:AUPSRVE|AUDCG|AUSCGIE|AUS|AUA|AUPCAP|CCJA|OHADA|CPCCS|Code\s+du\s+Travail|Code\s+Pénal|Code\s+Civil)\b",
        r"\bLoi\s+n°\s*[\d-]+",
    ]
    matches: list[str] = []
    for pat in patterns:
        matches.extend(re.findall(pat, text, flags=re.IGNORECASE))
    return _unique_preserve_order(matches)


def extract_parties_and_orgs(text: str) -> list[str]:
    """Identifie les personnes morales (SARL, SA, GIE), juridictions et personnes citées."""
    patterns = [
        r"\b(?:Société|Sté|Entreprise|Établissement|Banque|Tribunal|Cour\s+d['’]Appel|Cour\s+Suprême|CCJA)\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ0-9\s'’-]{2,40}",
        r"\b[A-ZÀ-Ÿ][A-Za-zÀ-ÿ0-9\s'’-]{2,30}\s+(?:SARL|SA|SAS|SURL|GIE)\b",
        r"\b(?:M\.|Mme|Monsieur|Madame|Maître|Me)\s+[A-ZÀ-Ÿ][a-zà-ÿ]+(?:\s+[A-ZÀ-Ÿ][A-Za-zÀ-ÿ-]+){0,2}",
    ]
    matches: list[str] = []
    for pat in patterns:
        matches.extend(re.findall(pat, text))
    return _unique_preserve_order(matches)


def classify_legal_document(text: str) -> str:
    """Classe automatiquement le document selon son vocabulaire juridique dominant."""
    lowered = text.lower()
    rules = [
        ("Contrat / Convention", ["contrat", "les parties conviennent", "article 1", "bail", "signataire"]),
        ("Décision de justice / Ordonnance", ["attendu que", "par ces motifs", "tribunal", "ordonne", "condamne"]),
        ("Assignation / Acte de procédure", ["assignation", "huissier", "par devant le tribunal", "requérant"]),
        ("Mise en demeure / Courrier officiel", ["mise en demeure", "sommation de payer", "sous huitaine", "préavis"]),
        ("Lettre de licenciement / Travail", ["licenciement", "faute lourde", "contrat de travail", "employeur"]),
        ("Facture / Pièce comptable", ["facture", "montant total", "ttc", "créance", "bon de commande"]),
    ]
    best_label = "Pièce juridique générale"
    best_score = 0
    for label, keywords in rules:
        score = sum(1 for kw in keywords if kw in lowered)
        if score > best_score:
            best_score = score
            best_label = label
    return best_label


def summarize_extractive(text: str, max_sentences: int = 3) -> str:
    """
    Produit un résumé extractif en sélectionnant les phrases les plus riches
    en termes juridiques (articles, montants, parties, décisions).
    """
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 30]
    if not sentences:
        return text[:400].strip()
    if len(sentences) <= max_sentences:
        return " ".join(sentences)

    legal_keywords = [
        "article", "ohada", "mali", "créance", "contrat", "tribunal",
        "licenciement", "bail", "paiement", "mise en demeure", "fcfa", "délai",
    ]
    scored: list[tuple[int, int, str]] = []
    for idx, sent in enumerate(sentences):
        lowered = sent.lower()
        score = sum(2 for kw in legal_keywords if kw in lowered)
        if idx == 0:
            score += 2  # La première phrase pose souvent l'objet du document.
        scored.append((score, idx, sent))

    top_sentences = sorted(scored, key=lambda x: (-x[0], x[1]))[:max_sentences]
    top_sentences.sort(key=lambda x: x[1])
    return " ".join(item[2] for item in top_sentences)


def analyze_document_nlp(text: str) -> dict:
    """
    Exécute le pipeline NLP complet sur un texte extrait et retourne un bilan structuré.

    Communique avec : `api/routes_documents.py`.
    """
    return {
        "dates": extract_dates(text),
        "amounts": extract_amounts(text),
        "legal_references": extract_legal_references(text),
        "parties_and_orgs": extract_parties_and_orgs(text),
        "document_category": classify_legal_document(text),
        "summary": summarize_extractive(text),
    }
