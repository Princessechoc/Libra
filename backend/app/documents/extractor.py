# ============================================================================
# EXTRACTEUR DE DOCUMENTS JURIDIQUES & OCR (extractor.py)
# ----------------------------------------------------------------------------
# Ce module gère l'ingestion de pièces juridiques hétérogènes :
# - PDF natifs (via PyMuPDF / fitz)
# - PDF scannés (détection automatique des pages sans texte -> rendu image -> OCR)
# - Documents Word (.docx via python-docx : paragraphes + tableaux)
# - Fichiers texte (.txt)
# - Images numérisées (.png, .jpg, .jpeg via RapidOCR)
# ============================================================================

# io permet de manipuler des flux d'octets en mémoire sans créer de fichiers temporaires inutiles.
import io

# Path facilite la lecture de l'extension du fichier (.pdf, .docx, etc.).
from pathlib import Path

# pymupdf est la bibliothèque de lecture rapide et de rendu haute résolution des fichiers PDF.
import pymupdf

# docx (python-docx) permet de lire les fichiers Microsoft Word (.docx).
import docx

# numpy & PIL (Pillow) convertissent les images en tableaux numériques pour l'OCR.
import numpy as np
from PIL import Image


# Variable globale pour charger le moteur RapidOCR une seule fois (gain de performance).
_ocr_engine = None


def _get_ocr_engine():
    """
    Initialise paresseusement (lazy loading) le moteur RapidOCR.
    Pourquoi ? Le chargement d'un modèle de vision ONNX prend ~1 seconde :
    on ne le charge que si l'utilisateur importe un document réellement scanné.
    """
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr_engine = RapidOCR()
    return _ocr_engine


def run_ocr_on_image_bytes(image_bytes: bytes) -> str:
    """
    Applique la reconnaissance optique de caractères (OCR) sur les octets d'une image.

    Paramètres :
    - image_bytes : contenu binaire d'une image PNG ou JPEG.

    Retour :
    - Texte reconnu ligne par ligne.
    """
    # Ouverture de l'image depuis la mémoire et conversion en mode RVB standard.
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    # Conversion en matrice NumPy (hauteur x largeur x 3 canaux couleur).
    image_array = np.array(image)
    engine = _get_ocr_engine()
    # RapidOCR retourne une liste de détections : [(boîte, texte, confiance), ...].
    result, _ = engine(image_array)
    if not result:
        return ""
    # Extraction du texte (indice 1 de chaque détection) assemblé ligne par ligne.
    lines = [item[1] for item in result if len(item) >= 2 and item[1]]
    return "\n".join(lines)


def extract_text_from_pdf(file_path: Path) -> tuple[str, bool]:
    """
    Extrait le texte d'un fichier PDF. Si une page contient très peu de texte
    (cas d'un document scanné), elle est convertie en image et lue par OCR.

    Paramètres :
    - file_path : chemin vers le fichier .pdf.

    Retour :
    - Tuple (texte_extrait, ocr_utilise).
    """
    pages_text: list[str] = []
    used_ocr = False

    # Ouverture du document PDF avec PyMuPDF.
    with pymupdf.open(file_path) as pdf_doc:
        for page_index, page in enumerate(pdf_doc, start=1):
            # Extraction directe de la couche texte du PDF.
            raw_text = page.get_text("text").strip()

            # Si moins de 25 caractères sont détectés, la page est probablement un scan image.
            if len(raw_text) < 25:
                # Rendu de la page PDF en image haute résolution (200 DPI = zoom ~2.7x).
                pixmap = page.get_pixmap(dpi=200)
                ocr_text = run_ocr_on_image_bytes(pixmap.tobytes("png")).strip()
                if ocr_text:
                    used_ocr = True
                    pages_text.append(f"[Page {page_index} - OCR]\n{ocr_text}")
                elif raw_text:
                    pages_text.append(f"[Page {page_index}]\n{raw_text}")
            else:
                pages_text.append(f"[Page {page_index}]\n{raw_text}")

    return "\n\n".join(pages_text).strip(), used_ocr


def extract_text_from_docx(file_path: Path) -> str:
    """
    Extrait le texte d'un document Word (.docx), y compris ses tableaux.

    Paramètres :
    - file_path : chemin vers le fichier .docx.

    Retour :
    - Texte complet du document.
    """
    document = docx.Document(str(file_path))
    blocks: list[str] = []

    # Lecture de tous les paragraphes non vides.
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            blocks.append(text)

    # Lecture des tableaux (souvent utilisés pour les décomptes financiers ou bordereaux de pièces).
    for table in document.tables:
        for row in table.rows:
            row_values = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_values:
                blocks.append(" | ".join(row_values))

    return "\n".join(blocks).strip()


def extract_text_from_txt(file_path: Path) -> str:
    """Lit un fichier texte brut en essayant UTF-8 puis Latin-1 (utile pour anciens fichiers)."""
    try:
        return file_path.read_text(encoding="utf-8").strip()
    except UnicodeDecodeError:
        return file_path.read_text(encoding="latin-1").strip()


def extract_document_content(file_path: Path) -> tuple[str, bool, str]:
    """
    Point d'entrée unique du module documentaire : choisit automatiquement la
    méthode d'extraction selon l'extension du fichier.

    Paramètres :
    - file_path : chemin vers le fichier enregistré sur le disque.

    Retour :
    - Tuple (texte_extrait, used_ocr, file_type_normalise).
    """
    ext = file_path.suffix.lower()

    if ext == ".pdf":
        text, used_ocr = extract_text_from_pdf(file_path)
        return text, used_ocr, "PDF"

    if ext == ".docx":
        return extract_text_from_docx(file_path), False, "DOCX"

    if ext == ".txt":
        return extract_text_from_txt(file_path), False, "TXT"

    if ext in {".png", ".jpg", ".jpeg"}:
        image_bytes = file_path.read_bytes()
        text = run_ocr_on_image_bytes(image_bytes)
        return text, True, "IMAGE_OCR"

    raise ValueError(f"Format de fichier non supporté : {ext}")
