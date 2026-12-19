# ============================================================================
# ROUTES DES DOSSIERS, DOCUMENTS (OCR + NLP) ET ANALYSES (routes_workspace.py)
# ----------------------------------------------------------------------------
# Regroupe la gestion sécurisée :
# - Des dossiers judiciaires (`/api/cases`)
# - De l'importation documentaire (`/api/documents/upload` & `/api/documents`)
# - Des analyses juridiques enregistrées (`/api/analyses`).
# ============================================================================

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.ai.nlp_extractor import analyze_document_nlp
from app.ai.rag_pipeline import index_user_document
from app.core.config import UPLOADS_DIR, settings
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import Conversation, Document, LegalCase, Message, SavedAnalysis, User
from app.documents.extractor import extract_document_content
from app.schemas.schemas import (
    CaseCreateRequest,
    CaseOut,
    ConversationOut,
    DocumentOut,
    SaveAnalysisRequest,
    SavedAnalysisOut,
)


router = APIRouter(prefix="/api", tags=["Dossiers & Documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}


# ============================================================================
# 1. DOSSIERS JUDICIAIRES
# ============================================================================
@router.get("/cases", response_model=list[CaseOut])
def list_cases(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(LegalCase)
        .filter(LegalCase.user_id == current_user.id)
        .order_by(LegalCase.created_at.desc())
        .all()
    )


@router.post("/cases", response_model=CaseOut, status_code=status.HTTP_201_CREATED)
def create_case(
    payload: CaseCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    legal_case = LegalCase(
        user_id=current_user.id,
        title=payload.title.strip(),
        jurisdiction=payload.jurisdiction.strip(),
        reference=payload.reference.strip(),
        description=payload.description.strip(),
    )
    db.add(legal_case)
    db.commit()
    db.refresh(legal_case)
    return legal_case


# ============================================================================
# 2. DOCUMENTS (UPLOAD SÉCURISÉ + EXTRACTION + OCR + NLP + INDEXATION RAG)
# ============================================================================
def _serialize_document(doc: Document) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        case_id=doc.case_id,
        used_ocr=doc.used_ocr,
        summary=doc.summary,
        extracted_entities=json.loads(doc.extracted_entities_json or "{}"),
        chunk_count=doc.chunk_count,
        created_at=doc.created_at,
    )


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return [_serialize_document(d) for d in docs]


@router.post("/documents/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    case_id: int | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Pipeline complet d'ingestion d'un document juridique :
    1. Validation de sécurité (extension autorisée + taille max + nom UUID).
    2. Sauvegarde dans un sous-répertoire isolé par utilisateur.
    3. Extraction texte (PyMuPDF / python-docx / TXT / RapidOCR).
    4. Extraction NLP (dates, montants, références légales, parties, résumé).
    5. Découpage en chunks et indexation vectorielle dans FAISS pour le RAG.
    """
    original_name = Path(file.filename or "document.txt").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Extension non autorisée ({ext}). Formats acceptés : PDF, DOCX, TXT, PNG, JPG.",
        )

    if case_id is not None:
        owned_case = (
            db.query(LegalCase)
            .filter(LegalCase.id == case_id, LegalCase.user_id == current_user.id)
            .first()
        )
        if not owned_case:
            raise HTTPException(status_code=404, detail="Dossier cible introuvable.")

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=400,
            detail="Le fichier dépasse la limite autorisée de 15 Mo.",
        )

    # Stockage cloisonné par utilisateur avec un nom aléatoire UUID (sécurité Path Traversal).
    user_folder = UPLOADS_DIR / f"user_{current_user.id}"
    user_folder.mkdir(parents=True, exist_ok=True)
    safe_path = user_folder / f"{uuid.uuid4().hex}{ext}"
    safe_path.write_bytes(raw_bytes)

    try:
        extracted_text, used_ocr, file_type = extract_document_content(safe_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le document : {exc}")

    if not extracted_text.strip():
        extracted_text = "[Document vide ou illisible même après analyse OCR.]"

    nlp_result = analyze_document_nlp(extracted_text)

    doc = Document(
        user_id=current_user.id,
        case_id=case_id,
        filename=original_name,
        stored_path=str(safe_path),
        file_type=file_type,
        used_ocr=used_ocr,
        extracted_text=extracted_text,
        summary=nlp_result["summary"],
        extracted_entities_json=json.dumps(
            {
                "dates": nlp_result["dates"],
                "amounts": nlp_result["amounts"],
                "legal_references": nlp_result["legal_references"],
                "parties_and_orgs": nlp_result["parties_and_orgs"],
                "document_category": nlp_result["document_category"],
            },
            ensure_ascii=False,
        ),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # Indexation RAG immédiate dans FAISS pour que LIBRA puisse citer ce document dès la question suivante.
    chunk_count = index_user_document(
        document_id=doc.id,
        user_id=current_user.id,
        case_id=case_id,
        filename=original_name,
        extracted_text=extracted_text,
    )
    doc.chunk_count = chunk_count
    db.commit()
    db.refresh(doc)

    return _serialize_document(doc)


# ============================================================================
# 3. ANALYSES ENREGISTRÉES
# ============================================================================
@router.get("/analyses", response_model=list[SavedAnalysisOut])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SavedAnalysis)
        .filter(SavedAnalysis.user_id == current_user.id)
        .order_by(SavedAnalysis.created_at.desc())
        .all()
    )
    return [
        SavedAnalysisOut(
            id=r.id,
            title=r.title,
            case_id=r.case_id,
            conversation_id=r.conversation_id,
            summary=r.summary,
            analysis_data=json.loads(r.analysis_json),
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/analyses", response_model=SavedAnalysisOut, status_code=status.HTTP_201_CREATED)
def save_analysis(
    payload: SaveAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.conversation_id is not None:
        owned_conv = (
            db.query(Conversation)
            .filter(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == current_user.id,
            )
            .first()
        )
        if not owned_conv:
            raise HTTPException(status_code=404, detail="Conversation introuvable.")

    row = SavedAnalysis(
        user_id=current_user.id,
        case_id=payload.case_id,
        conversation_id=payload.conversation_id,
        title=payload.title.strip(),
        summary=payload.summary.strip(),
        analysis_json=json.dumps(payload.analysis_data, ensure_ascii=False),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return SavedAnalysisOut(
        id=row.id,
        title=row.title,
        case_id=row.case_id,
        conversation_id=row.conversation_id,
        summary=row.summary,
        analysis_data=payload.analysis_data,
        created_at=row.created_at,
    )


@router.post("/analyses/{analysis_id}/conversation", response_model=ConversationOut)
def open_analysis_conversation(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Renvoie la conversation liée à une analyse enregistrée, pour l'ouvrir dans le chat.
    Si l'analyse n'est liée à aucune conversation (enregistrée avant cette fonction, ou
    conversation supprimée), une conversation est créée et reprend l'analyse sauvegardée.
    """
    row = (
        db.query(SavedAnalysis)
        .filter(SavedAnalysis.id == analysis_id, SavedAnalysis.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Analyse introuvable.")

    if row.conversation_id is not None:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == row.conversation_id, Conversation.user_id == current_user.id)
            .first()
        )
        if conv:
            return conv

    conv = Conversation(
        user_id=current_user.id,
        case_id=row.case_id,
        title=row.title[:255],
    )
    db.add(conv)
    db.flush()
    db.add(
        Message(
            conversation_id=conv.id,
            role="assistant",
            content=f"Analyse enregistrée : {row.title}\n\n{row.summary}",
            structured_analysis_json=row.analysis_json,
            sources_json="[]",
        )
    )
    row.conversation_id = conv.id
    db.commit()
    db.refresh(conv)
    return conv
