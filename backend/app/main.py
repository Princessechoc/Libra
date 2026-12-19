# ============================================================================
# POINT D'ENTRÉE DU SERVEUR BACKEND FASTAPI (main.py)
# ----------------------------------------------------------------------------
# Ce fichier assemble toute l'application serveur :
# 1. Crée les tables SQL si elles n'existent pas encore (`Base.metadata.create_all`).
# 2. Indexe au démarrage la bibliothèque juridique Mali & OHADA dans FAISS.
# 3. Configure le middleware CORS (autorise React sur localhost:5173 à appeler FastAPI).
# 4. Branche toutes les routes de l'API REST (`/api/auth`, `/api/conversations`, etc.).
# ============================================================================

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.ai.rag_pipeline import ensure_library_indexed
from app.api.routes_auth import router as auth_router
from app.api.routes_conversations import router as conversations_router
from app.api.routes_library_ai import router as library_ai_router
from app.api.routes_workspace import router as workspace_router
from app.core.config import settings
from app.db.database import Base, engine


def _ensure_schema_upgrades() -> None:
    """
    Ajoute les colonnes introduites après la création d'une base existante
    (`create_all` ne modifie pas les tables déjà présentes). Les données sont conservées.
    """
    columns = {c["name"] for c in inspect(engine).get_columns("saved_analyses")}
    if "conversation_id" not in columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE saved_analyses ADD COLUMN conversation_id INTEGER"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Cycle de vie du serveur : s'exécute une fois au démarrage avant d'accepter
    les requêtes HTTP, puis proprement à l'arrêt.
    """
    # Création automatique des tables relationnelles dans SQLite/PostgreSQL.
    Base.metadata.create_all(bind=engine)
    # Mise à niveau éventuelle d'une base créée avec une version précédente.
    _ensure_schema_upgrades()
    # Pré-indexation du corpus juridique Mali & OHADA dans FAISS.
    ensure_library_indexed()
    yield


app = FastAPI(
    title=settings.app_name,
    description="API REST de l'assistant juridique intelligent et pédagogique LIBRA (Mali & OHADA).",
    version="1.0.0",
    lifespan=lifespan,
)

# Middleware CORS : indispensable pour autoriser le frontend Vite (port 5173) à parler au backend (port 8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enregistrement modulaire des routeurs.
app.include_router(auth_router)
app.include_router(conversations_router)
app.include_router(workspace_router)
app.include_router(library_ai_router)


@app.get("/api/health")
def health_check():
    """Endpoint simple permettant de vérifier que le serveur LIBRA est actif."""
    return {"status": "ok", "service": "LIBRA Backend API"}
