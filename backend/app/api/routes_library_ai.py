# ============================================================================
# ROUTES BIBLIOTHÈQUE JURIDIQUE (routes_library_ai.py)
# ----------------------------------------------------------------------------
# Expose :
# - GET  /api/library : consultation et filtrage des textes Mali & OHADA.
# ============================================================================

from fastapi import APIRouter, Depends, Query

from app.ai.rag_pipeline import load_legal_library_items
from app.core.security import get_current_user
from app.db.models import User


router = APIRouter(prefix="/api", tags=["Bibliothèque juridique"])


@router.get("/library")
def get_legal_library(
    q: str = Query(default=""),
    current_user: User = Depends(get_current_user),
):
    """Retourne les textes de la bibliothèque juridique Mali & OHADA filtrés par mot-clé."""
    items = load_legal_library_items()
    if not q.strip():
        return items
    needle = q.strip().lower()
    return [
        item
        for item in items
        if needle in item["title"].lower()
        or needle in item["reference"].lower()
        or needle in item["content"].lower()
        or needle in item["category"].lower()
    ]
