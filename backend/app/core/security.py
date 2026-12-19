# ============================================================================
# SÉCURITÉ, AUTHENTIFICATION ET PERMISSIONS (security.py)
# ----------------------------------------------------------------------------
# Les dossiers juridiques sont confidentiels. Ce module implémente :
# 1. Le hachage irréversible des mots de passe avec bcrypt (on ne stocke JAMAIS
#    un mot de passe en clair en base de données).
# 2. La création et la vérification de jetons JWT (JSON Web Tokens).
# 3. Une dépendance FastAPI `get_current_user` qui protège chaque route privée.
# ============================================================================

# datetime & timedelta servent à fixer la date d'expiration des jetons JWT.
from datetime import datetime, timedelta, timezone

# bcrypt réalise le hachage sécurisé avec sel aléatoire (protection contre le piratage).
import bcrypt

# jwt (PyJWT) encode et décode les jetons d'authentification signés.
import jwt

# Outils FastAPI pour extraire le jeton "Authorization: Bearer ..." et renvoyer HTTP 401.
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

# Session SQLAlchemy pour rechercher l'utilisateur authentifié en base.
from sqlalchemy.orm import Session

# Configuration (clé secrète, algorithme) et connexion base de données.
from app.core.config import settings
from app.db.database import get_db
from app.db.models import User


# Schéma HTTP Bearer : FastAPI cherchera automatiquement l'en-tête "Authorization: Bearer <token>".
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """
    Transforme un mot de passe en clair en une empreinte cryptographique bcrypt.

    Paramètres :
    - plain_password : mot de passe tapé par l'utilisateur lors de l'inscription.

    Retour :
    - Chaîne de caractères hachée prête à être enregistrée dans la base de données.

    Communique avec : routes d'inscription (`auth.py`).
    """
    # Conversion du texte en octets UTF-8 exigée par bcrypt.
    password_bytes = plain_password.encode("utf-8")
    # Génération d'un sel aléatoire unique pour que deux mots de passe identiques donnent deux hash différents.
    salt = bcrypt.gensalt()
    # Calcul du hash sécurisé puis reconversion en texte pour le stocker en SQL.
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """
    Vérifie qu'un mot de passe tapé lors de la connexion correspond au hash stocké.

    Paramètres :
    - plain_password : mot de passe en clair saisi par l'utilisateur.
    - password_hash : empreinte bcrypt enregistrée dans la table `users`.

    Retour :
    - True si le mot de passe est exact, False sinon.
    """
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )


def create_access_token(user_id: int, email: str) -> str:
    """
    Génère un jeton JWT signé contenant l'identifiant et l'expiration de session.

    Paramètres :
    - user_id : identifiant numérique unique de l'utilisateur en base.
    - email : adresse e-mail de l'utilisateur.

    Retour :
    - Chaîne JWT encodée et signée avec `settings.secret_key`.
    """
    # Calcul de l'instant d'expiration en temps universel (UTC).
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    # Payload = informations publiques embarquées dans le jeton (ne jamais y mettre de mot de passe).
    payload = {
        "sub": str(user_id),
        "email": email,
        "exp": expire,
    }
    # Signature cryptographique : personne ne peut modifier "sub" sans connaître secret_key.
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dépendance FastAPI exécutée automatiquement avant chaque endpoint protégé.
    Vérifie la validité du jeton JWT et garantit que chaque utilisateur n'accède
    qu'à ses propres dossiers et conversations.

    Paramètres :
    - credentials : jeton extrait de l'en-tête HTTP Authorization.
    - db : session de base de données fournie par `get_db()`.

    Retour :
    - L'objet ORM `User` correspondant à l'utilisateur connecté.
    """
    # Préparation de l'erreur standard HTTP 401 (Non authentifié).
    unauthorized_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise ou session expirée.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or not credentials.credentials:
        raise unauthorized_exc

    try:
        # Décodage et vérification de la signature + de la date d'expiration du jeton.
        payload = jwt.decode(
            credentials.credentials,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = int(payload.get("sub", 0))
    except (jwt.PyJWTError, ValueError):
        raise unauthorized_exc

    # Recherche de l'utilisateur dans la base de données relationnelle.
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise unauthorized_exc

    return user
