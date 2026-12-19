# ============================================================================
# ROUTES D'AUTHENTIFICATION (routes_auth.py)
# ----------------------------------------------------------------------------
# Expose 3 endpoints REST :
# - POST /api/auth/register : crée un nouveau compte sécurisé (mot de passe haché).
# - POST /api/auth/login : vérifie les identifiants et renvoie un jeton JWT.
# - GET  /api/auth/me : renvoie le profil de l'utilisateur actuellement connecté.
# ============================================================================

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.db.database import get_db
from app.db.models import User
from app.schemas.schemas import (
    AuthResponse,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)


router = APIRouter(prefix="/api/auth", tags=["Authentification"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    """Inscrit un professionnel du droit et ouvre immédiatement sa session JWT."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un compte existe déjà avec cette adresse e-mail.",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        role=payload.role.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id, email=user.email)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """Authentifie un utilisateur existant et lui délivre un nouveau jeton JWT."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse e-mail ou mot de passe incorrect.",
        )

    token = create_access_token(user_id=user.id, email=user.email)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Retourne le profil de l'utilisateur authentifié grâce au jeton JWT."""
    return UserOut.model_validate(current_user)
