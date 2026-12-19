# ============================================================================
# CONFIGURATION CENTRALISÉE DU BACKEND LIBRA (config.py)
# ----------------------------------------------------------------------------
# Ce module rassemble tous les paramètres de l'application (chemins, clé JWT,
# base de données, choix des modèles d'IA). Centraliser la configuration évite
# d'écrire des mots de passe ou des chemins en dur partout dans le code.
# ============================================================================

# "os" permet d'interagir avec le système de fichiers et les variables d'environnement.
import os

# "Path" de pathlib offre une manière moderne et portable (Windows/Linux) de manipuler les chemins.
from pathlib import Path

# "BaseSettings" de pydantic_settings lit automatiquement un fichier ".env" s'il existe.
from pydantic_settings import BaseSettings, SettingsConfigDict


# Calcul du chemin racine du projet LIBRA (3 niveaux au-dessus de backend/app/core/config.py).
BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
LIBRARY_DIR = DATA_DIR / "bibliotheque_juridique"
VECTOR_INDEX_DIR = DATA_DIR / "vector_store"


class Settings(BaseSettings):
    """
    Objet de configuration typé de LIBRA.
    Chaque attribut peut être surchargé dans le fichier backend/.env.
    """

    # Nom affiché dans la documentation automatique Swagger (/docs).
    app_name: str = "LIBRA — Assistant Juridique Intelligent"

    # Clé secrète servant à signer les jetons JWT (à changer impérativement en production).
    secret_key: str = "libra-dev-secret-key-a-remplacer-en-production-2026"

    # Algorithme cryptographique utilisé pour signer les jetons JWT.
    jwt_algorithm: str = "HS256"

    # Durée de validité d'une session utilisateur (en minutes : 24 heures = 1440 min).
    access_token_expire_minutes: int = 1440

    # URL SQLAlchemy : SQLite par défaut pour démarrer immédiatement,
    # remplaçable par PostgreSQL via LIBRA_DATABASE_URL.
    database_url: str = f"sqlite:///{(DATA_DIR / 'libra.db').as_posix()}"

    # Configuration du fournisseur LLM génératif ("extractive_rag", "openai", "gemini", "ollama").
    llm_provider: str = "extractive_rag"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    ollama_url: str = "http://localhost:11434"

    # Modèles Transformer Hugging Face utilisés localement pour les briques IA du Master.
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    encoder_model: str = "distilbert-base-multilingual-cased"
    # Par défaut False : utilise les modèles s'ils sont déjà en cache local sans bloquer le démarrage.
    # Mettre à True (ou exécuter download_models.py) pour télécharger les poids Hugging Face.
    auto_download_models: bool = False

    # Taille maximale d'un document importé (en octets : 15 Mo).
    max_upload_bytes: int = 15 * 1024 * 1024

    # Indique à Pydantic de lire les variables commençant par "LIBRA_" dans backend/.env.
    model_config = SettingsConfigDict(
        env_prefix="LIBRA_",
        env_file=str(BASE_DIR / "backend" / ".env"),
        extra="ignore",
    )


# Instance unique réutilisable dans toute l'application.
settings = Settings()

# Création automatique des répertoires de données s'ils n'existent pas encore.
for directory in (DATA_DIR, UPLOADS_DIR, LIBRARY_DIR, VECTOR_INDEX_DIR):
    os.makedirs(directory, exist_ok=True)
