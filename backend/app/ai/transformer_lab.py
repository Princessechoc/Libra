import numpy as np
import torch
from transformers import AutoModel

from app.ai.tokenizer_lab import get_tokenizer, tokenize_legal_text
from app.core.config import settings


_encoder_model = None
_encoder_unavailable = False


def _get_encoder_model():
    """Charge un vrai Transformer Encoder Hugging Face avec sortie des poids d'attention."""
    global _encoder_model, _encoder_unavailable
    if _encoder_model is not None or _encoder_unavailable:
        return _encoder_model

    try:
        _encoder_model = AutoModel.from_pretrained(
            settings.encoder_model,
            output_attentions=True,
            local_files_only=not settings.auto_download_models,
        )
        _encoder_model.eval()  # Mode évaluation : désactive le dropout.
    except Exception:
        _encoder_unavailable = True
        _encoder_model = None
    return _encoder_model


def inspect_self_attention(text: str, max_tokens: int = 10) -> dict:
    """
    Exécute une passe avant (forward pass) dans le Transformer Encoder pour
    extraire la matrice des poids de Self-Attention entre les premiers tokens.

    Paramètres :
    - text : phrase juridique à inspecter.
    - max_tokens : nombre de tokens affichés dans la matrice (pour rester lisible).

    Retour :
    - Dictionnaire contenant le nom de la couche, les tokens, la matrice NxN
      normalisée par ligne (somme = 1 par softmax) et une explication pédagogique.
    """
    tokenizer, _ = get_tokenizer()
    model = _get_encoder_model()

    if tokenizer is not None and model is not None:
        inputs = tokenizer(
            text,
            truncation=True,
            max_length=max_tokens,
            return_tensors="pt",
        )
        # torch.no_grad() désactive le calcul des gradients (inutile hors entraînement).
        with torch.no_grad():
            outputs = model(**inputs)

        # outputs.attentions est un tuple (une matrice par couche Transformer).
        # Forme d'une couche : [batch=1, num_heads, seq_len, seq_len].
        last_layer_attention = outputs.attentions[-1][0]  # Dernière couche
        # Moyenne sur toutes les têtes d'attention (Multi-Head Attention).
        mean_attention = last_layer_attention.mean(dim=0).cpu().numpy()
        tokens = tokenizer.convert_ids_to_tokens(inputs["input_ids"][0].tolist())

        return {
            "layer_name": f"{settings.encoder_model} — Dernière couche Encoder (moyenne des têtes)",
            "tokens": tokens,
            "weights_matrix": [[round(float(v), 3) for v in row] for row in mean_attention],
            "explanation": (
                "Chaque ligne représente un token qui interroge les autres tokens de la phrase "
                "(Query · Key^T / sqrt(d_k) puis Softmax). La somme de chaque ligne vaut 1.00."
            ),
        }

    # Secours pédagogique hors-ligne calculant une attention Softmax synthétique sur les tokens.
    tok_data = tokenize_legal_text(text, max_tokens=max_tokens)
    tokens = tok_data["tokens"]
    n = len(tokens)
    raw = np.eye(n) * 1.6 + 0.25
    # Application du Softmax ligne par ligne : exp(x) / somme(exp(x)).
    exp_scores = np.exp(raw - np.max(raw, axis=1, keepdims=True))
    weights = exp_scores / np.sum(exp_scores, axis=1, keepdims=True)
    return {
        "layer_name": "Simulation pédagogique Self-Attention (Softmax(QK^T / sqrt(d_k)))",
        "tokens": tokens,
        "weights_matrix": [[round(float(v), 3) for v in row] for row in weights],
        "explanation": (
            "Visualisation de la matrice Softmax : chaque ligne distribue un poids total de 1.00 "
            "entre les tokens de la phrase (attention bidirectionnelle de type Encoder)."
        ),
    }
