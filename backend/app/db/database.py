# ============================================================================
# CONNEXION À LA BASE DE DONNÉES VIA L'ORM SQLALCHEMY (database.py)
# ----------------------------------------------------------------------------
# Concept pédagogique :
# Un ORM (Object-Relational Mapping) fait le pont entre nos classes Python et
# les tables SQL (SQLite en développement local, PostgreSQL en production).
# Changer de moteur (SQLite -> PostgreSQL) ne demande qu'une modification
# de l'URL dans `.env`, sans réécrire les requêtes métier.
# ============================================================================

# create_engine établit la connexion physique vers la base de données.
from sqlalchemy import create_engine

# declarative_base crée la classe mère de toutes nos tables ; sessionmaker fabrique des sessions.
from sqlalchemy.orm import declarative_base, sessionmaker

# Importation de la configuration contenant `database_url`.
from app.core.config import settings


# SQLite exige l'option `check_same_thread=False` pour autoriser plusieurs requêtes FastAPI simultanées.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

# Création du moteur SQLAlchemy.
engine = create_engine(settings.database_url, connect_args=connect_args)

# Fabrique de sessions : chaque requête HTTP ouvrira puis fermera sa propre transaction.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe de base dont hériteront tous les modèles ORM (`User`, `Conversation`, etc.).
Base = declarative_base()


def get_db():
    """
    Générateur FastAPI fournissant une session SQLAlchemy par requête HTTP,
    puis garantissant sa fermeture propre dans le bloc `finally` même en cas d'erreur.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
