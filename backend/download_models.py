
# SCRIPT DE TÉLÉCHARGEMENT DES MODÈLES TRANSFORMER HUGGING FACE

from sentence_transformers import SentenceTransformer
from transformers import AutoModel, AutoTokenizer

from app.core.config import settings


def main() -> None:
    print(f"Téléchargement du modèle d'embeddings : {settings.embedding_model}")
    SentenceTransformer(settings.embedding_model)

    print(f"Téléchargement du tokenizer et de l'Encoder : {settings.encoder_model}")
    AutoTokenizer.from_pretrained(settings.encoder_model)
    AutoModel.from_pretrained(settings.encoder_model, output_attentions=True)

    print("Tous les modèles Hugging Face sont prêts en cache local !")


if __name__ == "__main__":
    main()
