# ============================================================================
# SCHÉMAS PYDANTIC DE VALIDATION DES DONNÉES (schemas.py)
# ----------------------------------------------------------------------------
# Concept pédagogique :
# Pydantic valide automatiquement les données JSON reçues et renvoyées par l'API.
# Si un client oublie un champ obligatoire ou envoie un mauvais type, FastAPI
# bloque la requête immédiatement avec un message clair (HTTP 422).
# ============================================================================

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ============================================================================
# 1. AUTHENTIFICATION
# ============================================================================
class UserRegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=255)
    role: str = Field(default="Avocat", max_length=100)


class UserLoginRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ============================================================================
# 2. DOSSIERS JUDICIAIRES
# ============================================================================
class CaseCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    jurisdiction: str = Field(default="Mali / OHADA", max_length=120)
    reference: str = Field(default="", max_length=120)
    description: str = Field(default="")


class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    jurisdiction: str
    reference: str
    description: str
    created_at: datetime


# ============================================================================
# 3. CONVERSATIONS & MESSAGES
# ============================================================================
class ConversationCreateRequest(BaseModel):
    title: str = Field(default="Nouvelle consultation juridique", max_length=255)
    case_id: int | None = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    case_id: int | None
    created_at: datetime
    updated_at: datetime


class ContextConversationRequest(BaseModel):
    """Ouvre le chat sur un dossier ou un document (voir /api/conversations/open-context)."""

    kind: Literal["case", "document"]
    target_id: int
    # Si renseigné (document uniquement), le message est ajouté à cette conversation.
    conversation_id: int | None = None


class MessageCreateRequest(BaseModel):
    content: str = Field(..., min_length=1)
    mode: Literal["chat", "analysis"] = "chat"
    case_id: int | None = None


class SourceCitationOut(BaseModel):
    source_name: str
    source_type: str
    excerpt: str
    similarity_score: float


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    structured_analysis: dict[str, Any] | None = None
    sources: list[SourceCitationOut] = []
    created_at: datetime


class ChatExchangeResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut


# ============================================================================
# 4. DOCUMENTS & ANALYSES ENREGISTRÉES
# ============================================================================
class DocumentOut(BaseModel):
    id: int
    filename: str
    file_type: str
    case_id: int | None
    used_ocr: bool
    summary: str
    extracted_entities: dict[str, Any]
    chunk_count: int
    created_at: datetime


class SaveAnalysisRequest(BaseModel):
    title: str
    summary: str
    analysis_data: dict[str, Any]
    case_id: int | None = None
    conversation_id: int | None = None


class SavedAnalysisOut(BaseModel):
    id: int
    title: str
    case_id: int | None
    conversation_id: int | None = None
    summary: str
    analysis_data: dict[str, Any]
    created_at: datetime
