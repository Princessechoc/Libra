# LIBRA — Assistant Juridique Intelligent et Pédagogique

**LIBRA** est une application web d'assistance juridique intelligente dédiée aux professionnels du droit (avocats, magistrats, juristes, assistants juridiques), avec une priorité donnée au droit du **Mali** et de l'**espace OHADA**.

Ce projet a une double vocation :
1. **Outil métier d'aide à la décision** : analyse de dossiers, extraction documentaire (PDF, DOCX, TXT, OCR), recherche sémantique (RAG) dans les textes légaux et jurisprudences, cartographie des risques et propositions argumentées et sourcées.
2. **Projet pédagogique (Master Data Science)** : mise en pratique concrète et commentée de la tokenisation, des embeddings, des architectures Transformer (Encoder vs Decoder), du mécanisme d'attention, du NLP juridique, du pipeline RAG et de son évaluation scientifique.

> **Avertissement déontologique** : LIBRA est un outil d'aide à l'analyse. Il ne rend jamais de décision de justice et ne se substitue pas à l'appréciation souveraine d'un avocat ou d'un magistrat. Chaque analyse doit être sourcée et vérifiée.

---

## Comment lancer l'application

Toutes les commandes se lancent depuis le dossier racine du projet (celui qui contient `backend/`, `frontend/` et `tests/`). Remplacez `<chemin-du-projet>` par l'emplacement où vous avez décompressé LIBRA.

### 0. Installation (une seule fois)
Dans PowerShell :
```powershell
cd <chemin-du-projet>\backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\frontend
npm install
```
Optionnel : `.\venv\Scripts\python.exe download_models.py` (dans `backend`) pour télécharger les modèles Hugging Face.

### 1. Lancer le Backend (FastAPI + IA + RAG)
Dans un premier terminal PowerShell :
```powershell
cd <chemin-du-projet>\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- API disponible sur : `http://127.0.0.1:8000`
- Documentation interactive Swagger : `http://127.0.0.1:8000/docs`

### 2. Lancer le Frontend (React + TypeScript)
Dans un second terminal PowerShell :
```powershell
cd <chemin-du-projet>\frontend
npm run dev
```
- Interface web disponible sur : `http://localhost:5173`

> Raccourci : `lancer_libra.ps1` (à la racine) ouvre les deux terminaux automatiquement, une fois l'installation (étape 0) faite.

### 3. Lancer les tests automatisés et le benchmark RAG
```powershell
cd <chemin-du-projet>
.\backend\venv\Scripts\python.exe -m pytest tests\test_libra.py -v
```

---

## Structure du projet

- [frontend/](frontend) : Interface web React + TypeScript inspirée de ChatGPT.
- [backend/](backend) : Serveur FastAPI, sécurité JWT, base SQLAlchemy, extraction PDF/DOCX/OCR et briques IA (`app/ai/`).
- [data/bibliotheque_juridique/corpus_mali_ohada.json](data/bibliotheque_juridique/corpus_mali_ohada.json) : Socle juridique Mali & OHADA.
- [docs/architecture.md](docs/architecture.md) : Architecture logicielle complète.
- [docs/ia_data_science.md](docs/ia_data_science.md) : Documentation technique IA & Master Data Science.
- [tests/test_libra.py](tests/test_libra.py) : Tests d'intégration, sécurité, OCR et évaluation RAG.
