# re permet d'implémenter un découpage de secours simple si aucun tokenizer n'est téléchargé.
import re

# AutoTokenizer de Hugging Face charge le tokenizer officiel d'un Transformer préentraîné.
from transformers import AutoTokenizer

from app.core.config import settings


_tokenizer = None
_tokenizer_label = settings.encoder_model


def get_tokenizer():
    """
    Charge le tokenizer Transformer préentraîné (ex. distilbert-base-multilingual-cased).
    En environnement strictement hors-ligne sans cache local, fournit un objet
    de secours pédagogique transparent afin de ne jamais bloquer l'application.
    """
    global _tokenizer, _tokenizer_label
    if _tokenizer is not None:
        return _tokenizer, _tokenizer_label

    try:
        _tokenizer = AutoTokenizer.from_pretrained(
            settings.encoder_model,
            local_files_only=not settings.auto_download_models,
        )
        _tokenizer_label = settings.encoder_model
    except Exception:
        # Secours pédagogique déterministe si le modèle Hugging Face n'est pas en cache hors-ligne.
        _tokenizer = None
        _tokenizer_label = "libra-wordpiece-fallback (mode hors-ligne)"
    return _tokenizer, _tokenizer_label


def tokenize_legal_text(text: str, max_tokens: int = 32) -> dict:
    """
    Transforme une phrase juridique en tokens et en identifiants numériques (Token IDs).

    Paramètres :
    - text : phrase ou extrait juridique à analyser.
    - max_tokens : limite d'affichage pour garder une visualisation lisible.

    Retour :
    - Dictionnaire contenant `tokens`, `token_ids` et `tokenizer_name`.

    Communique avec : `transformer_lab.py`, `api/routes_ai_lab.py`.
    """
    tokenizer, label = get_tokenizer()

    if tokenizer is not None:
        # encode_plus ajoute les tokens spéciaux [CLS] (début) et [SEP] (fin) utilisés par BERT.
        encoded = tokenizer(
            text,
            truncation=True,
            max_length=max_tokens,
            return_tensors=None,
        )
        token_ids: list[int] = encoded["input_ids"]
        tokens: list[str] = tokenizer.convert_ids_to_tokens(token_ids)
        return {
            "tokens": tokens,
            "token_ids": token_ids,
            "tokenizer_name": label,
        }

    # Mode secours hors-ligne : découpage explicite en mots/ponctuation + hash stable mod 30000.
    raw_tokens = ["[CLS]"] + re.findall(r"\w+|[^\w\s]", text)[: max_tokens - 2] + ["[SEP]"]
    fallback_ids = [
        101 if tok == "[CLS]" else 102 if tok == "[SEP]" else (sum(ord(c) * (i + 1) for i, c in enumerate(tok)) % 29000) + 1000
        for tok in raw_tokens
    ]
    return {
        "tokens": raw_tokens,
        "token_ids": fallback_ids,
        "tokenizer_name": label,
    }
