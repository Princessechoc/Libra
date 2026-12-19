# ============================================================================
# MODÈLES DE BASE DE DONNÉES (ORM SQLALCHEMY) — models.py
# ----------------------------------------------------------------------------
# Chaque classe Python ci-dessous correspond à une TABLE dans la base SQL :
# - User : comptes utilisateurs sécurisés (avocats, magistrats, juristes).
# - LegalCase : dossiers judiciaires (cloisonnés par user_id).
# - Conversation : fils de discussion multiples avec LIBRA.
# - Message : messages utilisateur et réponses structurées de LIBRA.
# - Document : fichiers importés (PDF, DOCX, TXT, OCR) + entités NLP extraites.
# - SavedAnalysis : analyses juridiques et cartographies de risques sauvegardées.
# ============================================================================

# datetime permet d'enregistrer automatiquement l'horodatage de création.
from datetime import datetime, timezone

# Types de colonnes et relations SQLAlchemy.
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

# Classe mère déclarée dans database.py.
from app.db.database import Base


def utc_now() -> datetime:
    """Retourne la date/heure actuelle en UTC pour horodater les enregistrements."""
    return datetime.now(timezone.utc)


class User(Base):
    """Table `users` : stocke les professionnels du droit inscrits sur LIBRA."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(100), default="Avocat", nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relations : un utilisateur possède ses propres dossiers, conversations, documents et analyses.
    cases = relationship("LegalCase", back_populates="owner", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="owner", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    analyses = relationship("SavedAnalysis", back_populates="owner", cascade="all, delete-orphan")


class LegalCase(Base):
    """Table `legal_cases` : représente un dossier judiciaire suivi par l'utilisateur."""

    __tablename__ = "legal_cases"

    id = Column(Integer, primary_key=True, index=True)
    # Clé étrangère : garantit l'isolation stricte des dossiers entre utilisateurs.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    jurisdiction = Column(String(120), default="Mali / OHADA", nullable=False)
    reference = Column(String(120), default="", nullable=False)
    description = Column(Text, default="", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    owner = relationship("User", back_populates="cases")
    documents = relationship("Document", back_populates="legal_case")


class Conversation(Base):
    """Table `conversations` : permet de gérer plusieurs fils de discussion."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("legal_cases.id"), nullable=True)
    title = Column(String(255), default="Nouvelle consultation juridique", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    owner = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    """Table `messages` : stocke chaque question posée et la réponse structurée de LIBRA."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    role = Column(String(30), nullable=False)  # "user" ou "assistant"
    content = Column(Text, nullable=False)
    # Champs sérialisés en JSON pour conserver tableaux d'analyse et sources RAG.
    structured_analysis_json = Column(Text, nullable=True)
    sources_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    conversation = relationship("Conversation", back_populates="messages")


class Document(Base):
    """Table `documents` : métadonnées, texte extrait et entités NLP des pièces importées."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("legal_cases.id"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    # Chemin sécurisé généré par UUID sur le disque (évite les failles Path Traversal).
    stored_path = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=False)
    used_ocr = Column(Boolean, default=False, nullable=False)
    extracted_text = Column(Text, nullable=False)
    summary = Column(Text, default="", nullable=False)
    extracted_entities_json = Column(Text, default="{}", nullable=False)
    chunk_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    owner = relationship("User", back_populates="documents")
    legal_case = relationship("LegalCase", back_populates="documents")


class SavedAnalysis(Base):
    """Table `saved_analyses` : sauvegarde des analyses juridiques validées par l'utilisateur."""

    __tablename__ = "saved_analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    case_id = Column(Integer, ForeignKey("legal_cases.id"), nullable=True)
    # Conversation d'où provient l'analyse : permet de la rouvrir depuis « Analyses enregistrées ».
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    analysis_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    owner = relationship("User", back_populates="analyses")
