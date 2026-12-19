# ============================================================================
# ROUTES DES CONVERSATIONS ET DU DIALOGUE RAG (routes_conversations.py)
# ----------------------------------------------------------------------------
# Permet à chaque utilisateur de :
# - Créer plusieurs conversations (liées ou non à un dossier judiciaire)
# - Consulter son historique complet
# - Supprimer une conversation
# - Envoyer une question juridique (mode "chat") ou demander une analyse
#   juridique complète avec cartographie des risques (mode "analysis").
# ============================================================================

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.legal_analyzer import build_structured_legal_analysis
from app.ai.rag_pipeline import run_rag_query
from app.api.conversation_context import build_case_intro, build_document_intro
from app.core.security import get_current_user
from app.db.database import get_db
from app.db.models import (
    Conversation,
    Document,
    LegalCase,
    Message,
    SavedAnalysis,
    User,
    utc_now,
)
from app.schemas.schemas import (
    ChatExchangeResponse,
    ContextConversationRequest,
    ConversationCreateRequest,
    ConversationOut,
    MessageCreateRequest,
    MessageOut,
)


router = APIRouter(prefix="/api/conversations", tags=["Conversations"])


def _serialize_message(msg: Message) -> MessageOut:
    """Convertit un objet SQLAlchemy Message en schéma JSON propre pour le frontend."""
    structured = (
        json.loads(msg.structured_analysis_json)
        if msg.structured_analysis_json
        else None
    )
    sources = json.loads(msg.sources_json) if msg.sources_json else []
    return MessageOut(
        id=msg.id,
        role=msg.role,
        content=msg.content,
        structured_analysis=structured,
        sources=sources,
        created_at=msg.created_at,
    )


@router.get("", response_model=list[ConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Liste uniquement les conversations appartenant à l'utilisateur connecté."""
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crée une nouvelle conversation (en vérifiant que le dossier éventuel appartient au user)."""
    if payload.case_id is not None:
        owned_case = (
            db.query(LegalCase)
            .filter(LegalCase.id == payload.case_id, LegalCase.user_id == current_user.id)
            .first()
        )
        if not owned_case:
            raise HTTPException(status_code=404, detail="Dossier introuvable.")

    conv = Conversation(
        user_id=current_user.id,
        case_id=payload.case_id,
        title=payload.title.strip() or "Nouvelle consultation juridique",
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.post("/open-context", response_model=ConversationOut)
def open_context_conversation(
    payload: ContextConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Amène l'utilisateur dans le chat sur un sujet précis, avec un premier message de LIBRA :
    - kind="case" : ouvre (ou rouvre) la conversation du dossier activé.
    - kind="document" : présente le document importé, dans la conversation indiquée
      (conversation_id) ou dans une nouvelle conversation.
    """
    if payload.kind == "case":
        legal_case = (
            db.query(LegalCase)
            .filter(LegalCase.id == payload.target_id, LegalCase.user_id == current_user.id)
            .first()
        )
        if not legal_case:
            raise HTTPException(status_code=404, detail="Dossier introuvable.")

        title = f"Dossier : {legal_case.title}"[:255]
        existing = (
            db.query(Conversation)
            .filter(
                Conversation.user_id == current_user.id,
                Conversation.case_id == legal_case.id,
                Conversation.title == title,
            )
            .order_by(Conversation.updated_at.desc())
            .first()
        )
        if existing:
            return existing

        documents = (
            db.query(Document)
            .filter(Document.user_id == current_user.id, Document.case_id == legal_case.id)
            .order_by(Document.created_at.asc())
            .all()
        )
        analyses_count = (
            db.query(SavedAnalysis)
            .filter(SavedAnalysis.user_id == current_user.id, SavedAnalysis.case_id == legal_case.id)
            .count()
        )
        conv = Conversation(user_id=current_user.id, case_id=legal_case.id, title=title)
        db.add(conv)
        db.flush()
        db.add(
            Message(
                conversation_id=conv.id,
                role="assistant",
                content=build_case_intro(legal_case, documents, analyses_count),
            )
        )
        db.commit()
        db.refresh(conv)
        return conv

    # kind == "document"
    doc = (
        db.query(Document)
        .filter(Document.id == payload.target_id, Document.user_id == current_user.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable.")

    if payload.conversation_id is not None:
        conv = (
            db.query(Conversation)
            .filter(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == current_user.id,
            )
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation introuvable.")
    intro = build_document_intro(doc)
    if payload.conversation_id is None:
        title = f"Document : {doc.filename}"[:255]
        # Si ce document a déjà sa conversation de présentation, on la rouvre.
        for previous in (
            db.query(Conversation)
            .filter(Conversation.user_id == current_user.id, Conversation.title == title)
            .order_by(Conversation.updated_at.desc())
            .all()
        ):
            first_message = (
                db.query(Message)
                .filter(Message.conversation_id == previous.id)
                .order_by(Message.id.asc())
                .first()
            )
            if first_message and first_message.content == intro:
                return previous
        conv = Conversation(user_id=current_user.id, case_id=doc.case_id, title=title)
        db.add(conv)
        db.flush()

    db.add(Message(conversation_id=conv.id, role="assistant", content=intro))
    conv.updated_at = utc_now()
    db.commit()
    db.refresh(conv)
    return conv


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Supprime une conversation appartenant à l'utilisateur connecté."""
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")
    # Les analyses enregistrées restent consultables : on retire seulement leur lien vers ce fil.
    db.query(SavedAnalysis).filter(SavedAnalysis.conversation_id == conv.id).update(
        {SavedAnalysis.conversation_id: None}
    )
    db.delete(conv)
    db.commit()


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Renvoie l'historique ordonné des messages d'une conversation autorisée."""
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")

    msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )
    return [_serialize_message(m) for m in msgs]


@router.post("/{conversation_id}/messages", response_model=ChatExchangeResponse)
def send_message(
    conversation_id: int,
    payload: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Enregistre la question du juriste, exécute le RAG (et l'analyse juridique
    si demandée ou détectée) puis enregistre et retourne la réponse sourcée.
    """
    conv = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable.")

    # Si c'est le tout premier message d'un chat générique, on renomme la conversation automatiquement.
    existing_count = db.query(Message).filter(Message.conversation_id == conv.id).count()
    if existing_count == 0 and conv.title == "Nouvelle consultation juridique":
        conv.title = payload.content.strip()[:55]

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.content.strip(),
    )
    db.add(user_msg)
    db.flush()

    # Récupération des 4 derniers échanges pour préserver le fil conversationnel.
    previous_msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id, Message.id != user_msg.id)
        .order_by(Message.id.desc())
        .limit(4)
        .all()
    )
    history = [{"role": m.role, "content": m.content} for m in reversed(previous_msgs)]

    effective_case_id = payload.case_id if payload.case_id is not None else conv.case_id

    # Exécution du pipeline RAG (recherche vectorielle FAISS + génération ancrée).
    rag_answer, sources = run_rag_query(
        question=payload.content,
        user_id=current_user.id,
        case_id=effective_case_id,
        conversation_history=history,
    )

    # Déclenche automatiquement l'analyse structurée si mode="analysis" ou mots-clés d'analyse.
    wants_analysis = payload.mode == "analysis" or any(
        kw in payload.content.lower()
        for kw in ["analyse", "risque", "dossier", "recommandation", "qualifier", "litige"]
    )

    structured_analysis = None
    if wants_analysis:
        doc_query = db.query(Document).filter(Document.user_id == current_user.id)
        if effective_case_id is not None:
            doc_query = doc_query.filter(Document.case_id == effective_case_id)
        case_docs = doc_query.all()
        docs_text = "\n\n".join(d.extracted_text[:3000] for d in case_docs)
        structured_analysis = build_structured_legal_analysis(
            query_text=payload.content,
            case_documents_text=docs_text,
            retrieved_sources=sources,
        )

    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=rag_answer,
        structured_analysis_json=(
            json.dumps(structured_analysis, ensure_ascii=False)
            if structured_analysis
            else None
        ),
        sources_json=json.dumps(sources, ensure_ascii=False),
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatExchangeResponse(
        user_message=_serialize_message(user_msg),
        assistant_message=_serialize_message(assistant_msg),
    )
