# ============================================================================
# MESSAGES D'OUVERTURE CONTEXTUELS (conversation_context.py)
# ----------------------------------------------------------------------------
# Quand l'utilisateur active un dossier, importe un document ou rouvre une
# analyse enregistrée, LIBRA l'amène directement dans le chat avec un premier
# message qui présente le sujet. Ces messages sont composés à partir des
# données déjà extraites (aucun appel au modèle) : ils sont donc instantanés.
# ============================================================================

import json

from app.db.models import Document, LegalCase


def _entities(doc: Document) -> dict:
    try:
        return json.loads(doc.extracted_entities_json or "{}")
    except json.JSONDecodeError:
        return {}


def build_case_intro(legal_case: LegalCase, documents: list[Document], analyses_count: int) -> str:
    """Présentation du dossier activé : faits, pièces rattachées, analyses déjà enregistrées."""
    lines = [
        f"Dossier « {legal_case.title} » activé.",
        "",
        f"Juridiction : {legal_case.jurisdiction}",
        f"Référence : {legal_case.reference or 'non renseignée'}",
        "",
        "Contexte et faits :",
        legal_case.description.strip() or "Aucun résumé des faits n'a été renseigné pour ce dossier.",
        "",
    ]
    if documents:
        lines.append(f"Pièces rattachées ({len(documents)}) :")
        for doc in documents:
            category = _entities(doc).get("document_category")
            lines.append(f"- {doc.filename}" + (f" ({category})" if category else ""))
    else:
        lines.append(
            "Aucune pièce n'est encore rattachée à ce dossier. "
            "Utilisez « Importer un document » pour en ajouter : je pourrai alors m'appuyer dessus."
        )
    if analyses_count:
        lines += ["", f"Analyses déjà enregistrées pour ce dossier : {analyses_count}."]
    lines += [
        "",
        "Mes réponses s'appuieront sur ce dossier et ses pièces. Vous pouvez par exemple me demander "
        "d'identifier les faits, les risques juridiques et les pièces manquantes, "
        "ou me poser une question de droit précise.",
    ]
    return "\n".join(lines)


def build_document_intro(doc: Document) -> str:
    """Présentation d'un document tout juste importé et indexé."""
    entities = _entities(doc)
    ocr = ", lecture OCR appliquée" if doc.used_ocr else ""
    lines = [
        f"Document « {doc.filename} » importé et indexé ({doc.chunk_count} fragments{ocr}).",
        "",
        f"Catégorie détectée : {entities.get('document_category') or 'non déterminée'}",
        "",
        "Résumé :",
        doc.summary.strip() or "Aucun résumé disponible.",
    ]
    details = [
        ("Dates", entities.get("dates")),
        ("Montants", entities.get("amounts")),
        ("Références légales", entities.get("legal_references")),
        ("Parties / organisations", entities.get("parties_and_orgs")),
    ]
    found = [(label, values) for label, values in details if values]
    if found:
        lines += ["", "Éléments repérés :"]
        lines += [f"- {label} : {', '.join(values)}" for label, values in found]
    lines += [
        "",
        "Vous pouvez maintenant m'interroger sur ce document : résumé détaillé, "
        "points de risque, qualification juridique ou pièces manquantes.",
    ]
    return "\n".join(lines)
