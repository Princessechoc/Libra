import io
import sys
from pathlib import Path

import docx
import pymupdf
from fastapi.testclient import TestClient

# Ajoute le dossier backend/ au PYTHONPATH pour importer `app.main` proprement.
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.embeddings import cosine_similarity, embed_texts  # noqa: E402
from app.ai.evaluation import evaluate_rag_system  # noqa: E402
from app.ai.tokenizer_lab import tokenize_legal_text  # noqa: E402
from app.ai.transformer_lab import inspect_self_attention  # noqa: E402
from app.main import app  # noqa: E402


def test_full_libra_workflow():
    """Teste le parcours complet de l'application LIBRA de bout en bout."""
    with TestClient(app) as client:
        # 1. Santé du serveur
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # 2. Inscription de deux utilisateurs distincts pour tester la confidentialité
        user_a = client.post(
            "/api/auth/register",
            json={
                "email": "avocat.a@libra-test.ml",
                "password": "password123",
                "full_name": "Me Aïssata Diallo",
                "role": "Avocat",
            },
        )
        if user_a.status_code == 400:
            user_a = client.post(
                "/api/auth/login",
                json={"email": "avocat.a@libra-test.ml", "password": "password123"},
            )
        assert user_a.status_code in (200, 201)
        headers_a = {"Authorization": f"Bearer {user_a.json()['access_token']}"}

        user_b = client.post(
            "/api/auth/register",
            json={
                "email": "juriste.b@libra-test.ml",
                "password": "password123",
                "full_name": "M. Moussa Keïta",
                "role": "Juriste",
            },
        )
        if user_b.status_code == 400:
            user_b = client.post(
                "/api/auth/login",
                json={"email": "juriste.b@libra-test.ml", "password": "password123"},
            )
        assert user_b.status_code in (200, 201)
        headers_b = {"Authorization": f"Bearer {user_b.json()['access_token']}"}

        # 3. Création d'un dossier judiciaire par l'utilisateur A
        case_resp = client.post(
            "/api/cases",
            headers=headers_a,
            json={
                "title": "Litige Société Mali Distribution SARL",
                "jurisdiction": "Mali / OHADA",
                "reference": "RG-2026-TEST",
                "description": "Recouvrement de facture impayée.",
            },
        )
        assert case_resp.status_code == 201
        case_id = case_resp.json()["id"]

        # Vérifie que l'utilisateur B NE VOIT PAS le dossier de A
        cases_b = client.get("/api/cases", headers=headers_b)
        assert cases_b.status_code == 200
        assert all(c["id"] != case_id for c in cases_b.json())

        # 4. Importation d'un document DOCX contenant entités juridiques (dates, montants, lois)
        word_doc = docx.Document()
        word_doc.add_paragraph(
            "CONTRAT DE PRESTATION conclu le 14 mars 2025 entre la Société Bamako Tech SARL "
            "et M. Ibrahim Coulibaly pour un montant de 4 500 000 FCFA. "
            "En cas de litige, il est fait application de l'article 1er de l'AUPSRVE."
        )
        buf = io.BytesIO()
        word_doc.save(buf)

        upload_docx = client.post(
            "/api/documents/upload",
            headers=headers_a,
            files={
                "file": (
                    "contrat_bamako.docx",
                    buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"case_id": str(case_id)},
        )
        assert upload_docx.status_code == 201
        doc_json = upload_docx.json()
        assert doc_json["chunk_count"] >= 1
        assert len(doc_json["extracted_entities"]["dates"]) >= 1
        assert len(doc_json["extracted_entities"]["amounts"]) >= 1

        # 4b. Importation d'un document PDF natif via PyMuPDF
        pdf_doc = pymupdf.open()
        page = pdf_doc.new_page()
        page.insert_text(
            (72, 72),
            "MISE EN DEMEURE du 20 avril 2025. Creance certaine de 4 500 000 FCFA.",
        )
        pdf_bytes = pdf_doc.tobytes()
        pdf_doc.close()

        upload_pdf = client.post(
            "/api/documents/upload",
            headers=headers_a,
            files={"file": ("mise_en_demeure.pdf", pdf_bytes, "application/pdf")},
            data={"case_id": str(case_id)},
        )
        assert upload_pdf.status_code == 201
        assert upload_pdf.json()["file_type"] == "PDF"

        # 5. Création d'une conversation et demande d'analyse juridique + cartographie des risques
        conv_resp = client.post(
            "/api/conversations",
            headers=headers_a,
            json={"title": "Analyse créance Bamako Tech", "case_id": case_id},
        )
        assert conv_resp.status_code == 201
        conv_id = conv_resp.json()["id"]

        chat_resp = client.post(
            f"/api/conversations/{conv_id}/messages",
            headers=headers_a,
            json={
                "content": "Analyse les risques de recouvrement de la créance de 4 500 000 FCFA selon l'AUPSRVE.",
                "mode": "analysis",
                "case_id": case_id,
            },
        )
        assert chat_resp.status_code == 200
        assistant_msg = chat_resp.json()["assistant_message"]
        assert len(assistant_msg["sources"]) >= 1
        assert assistant_msg["structured_analysis"] is not None
        assert len(assistant_msg["structured_analysis"]["risks"]) >= 1
        assert len(assistant_msg["structured_analysis"]["recommendations"]) >= 1

        # 6. Moteur IA : tokenisation, embeddings, similarité cosinus, self-attention
        phrase_a = "L'injonction de payer exige une créance certaine, liquide et exigible."
        phrase_b = "La dette doit être incontestable et chiffrée."
        tok = tokenize_legal_text(phrase_a)
        assert len(tok["tokens"]) == len(tok["token_ids"])
        vectors = embed_texts([phrase_a, phrase_b])
        assert vectors.shape[1] > 0
        assert -1.0 <= cosine_similarity(vectors[0], vectors[1]) <= 1.0
        assert len(inspect_self_attention(phrase_a)["weights_matrix"]) > 0

        # La rubrique « Laboratoire IA (Master) » a été retirée : ses routes n'existent plus.
        assert client.post("/api/ai-lab/inspect", headers=headers_a, json={}).status_code == 404
        assert client.post("/api/ai-lab/evaluate", headers=headers_a).status_code == 404

        # 7. Sauvegarde d'une analyse juridique dans Mes analyses
        save_resp = client.post(
            "/api/analyses",
            headers=headers_a,
            json={
                "title": "Analyse créance Bamako Tech",
                "summary": assistant_msg["structured_analysis"]["dispute_nature"],
                "analysis_data": assistant_msg["structured_analysis"],
                "case_id": case_id,
                "conversation_id": conv_id,
            },
        )
        assert save_resp.status_code == 201
        assert save_resp.json()["conversation_id"] == conv_id
        assert len(client.get("/api/analyses", headers=headers_a).json()) >= 1
        # Vérifie que l'utilisateur B ne voit pas l'analyse de A
        assert len(client.get("/api/analyses", headers=headers_b).json()) == 0

        # 7b. Clic sur une analyse enregistrée -> sa conversation d'origine s'ouvre dans le chat
        analysis_id = save_resp.json()["id"]
        reopen = client.post(f"/api/analyses/{analysis_id}/conversation", headers=headers_a)
        assert reopen.status_code == 200
        assert reopen.json()["id"] == conv_id
        # L'utilisateur B ne peut ni ouvrir l'analyse de A, ni la lier à une conversation de A
        assert client.post(f"/api/analyses/{analysis_id}/conversation", headers=headers_b).status_code == 404
        steal = client.post(
            "/api/analyses",
            headers=headers_b,
            json={"title": "x", "summary": "x", "analysis_data": {}, "conversation_id": conv_id},
        )
        assert steal.status_code == 404

        # Analyse sans conversation liée (ou conversation supprimée) : une conversation est recréée
        conv2 = client.post(
            "/api/conversations", headers=headers_a, json={"title": "Fil à supprimer", "case_id": case_id}
        ).json()["id"]
        linked = client.post(
            "/api/analyses",
            headers=headers_a,
            json={
                "title": "Analyse orpheline",
                "summary": "Résumé de test",
                "analysis_data": assistant_msg["structured_analysis"],
                "case_id": case_id,
                "conversation_id": conv2,
            },
        ).json()
        assert client.delete(f"/api/conversations/{conv2}", headers=headers_a).status_code == 204
        listed = {a["id"]: a for a in client.get("/api/analyses", headers=headers_a).json()}
        assert listed[linked["id"]]["conversation_id"] is None
        recreated = client.post(f"/api/analyses/{linked['id']}/conversation", headers=headers_a).json()
        recreated_msgs = client.get(
            f"/api/conversations/{recreated['id']}/messages", headers=headers_a
        ).json()
        assert len(recreated_msgs) == 1
        assert recreated_msgs[0]["content"].startswith("Analyse enregistrée : Analyse orpheline")
        assert recreated_msgs[0]["structured_analysis"] is not None
        again = client.post(f"/api/analyses/{linked['id']}/conversation", headers=headers_a).json()
        assert again["id"] == recreated["id"]
        relisted = {a["id"]: a for a in client.get("/api/analyses", headers=headers_a).json()}
        assert relisted[linked["id"]]["conversation_id"] == recreated["id"]

        # 7c. Activer un dossier -> le chat s'ouvre sur le dossier, avec la présentation de LIBRA
        open_case = client.post(
            "/api/conversations/open-context",
            headers=headers_a,
            json={"kind": "case", "target_id": case_id},
        )
        assert open_case.status_code == 200
        case_conv = open_case.json()
        assert case_conv["case_id"] == case_id
        assert case_conv["title"].startswith("Dossier : ")
        case_msgs = client.get(f"/api/conversations/{case_conv['id']}/messages", headers=headers_a).json()
        assert len(case_msgs) == 1 and case_msgs[0]["role"] == "assistant"
        for expected in ("Litige Société Mali Distribution SARL", "RG-2026-TEST",
                         "Recouvrement de facture impayée.", "contrat_bamako.docx", "mise_en_demeure.pdf"):
            assert expected in case_msgs[0]["content"]
        # Réactiver le même dossier rouvre la même conversation, sans doublon de message
        case_conv_again = client.post(
            "/api/conversations/open-context",
            headers=headers_a,
            json={"kind": "case", "target_id": case_id},
        ).json()
        assert case_conv_again["id"] == case_conv["id"]
        assert len(client.get(f"/api/conversations/{case_conv['id']}/messages", headers=headers_a).json()) == 1

        # 7d. Importer un document -> le chat s'ouvre sur le document, avec sa présentation
        doc_id = doc_json["id"]
        open_doc = client.post(
            "/api/conversations/open-context",
            headers=headers_a,
            json={"kind": "document", "target_id": doc_id},
        )
        assert open_doc.status_code == 200
        doc_conv = open_doc.json()
        assert doc_conv["title"] == "Document : contrat_bamako.docx"
        doc_msgs = client.get(f"/api/conversations/{doc_conv['id']}/messages", headers=headers_a).json()
        assert len(doc_msgs) == 1
        assert "contrat_bamako.docx" in doc_msgs[0]["content"] and "Résumé" in doc_msgs[0]["content"]
        assert "4 500 000" in doc_msgs[0]["content"]
        assert client.post(
            "/api/conversations/open-context",
            headers=headers_a,
            json={"kind": "document", "target_id": doc_id},
        ).json()["id"] == doc_conv["id"]
        # Import depuis le chat : la présentation s'ajoute à la conversation en cours
        host = client.post("/api/conversations", headers=headers_a, json={"title": "Fil en cours"}).json()["id"]
        appended = client.post(
            "/api/conversations/open-context",
            headers=headers_a,
            json={"kind": "document", "target_id": doc_id, "conversation_id": host},
        )
        assert appended.json()["id"] == host
        assert len(client.get(f"/api/conversations/{host}/messages", headers=headers_a).json()) == 1
        # Cloisonnement : B ne peut ouvrir ni le dossier ni le document de A
        for kind, target in (("case", case_id), ("document", doc_id)):
            denied = client.post(
                "/api/conversations/open-context",
                headers=headers_b,
                json={"kind": kind, "target_id": target},
            )
            assert denied.status_code == 404

        # 8. Test anti-hallucination : question hors-corpus -> aucune source inventée
        out_of_scope = client.post(
            f"/api/conversations/{conv_id}/messages",
            headers=headers_a,
            json={"content": "Comment cuisiner une tarte aux fraises avec du chocolat ?", "mode": "chat"},
        )
        assert out_of_scope.status_code == 200
        oos_msg = out_of_scope.json()["assistant_message"]
        assert "Aucune source juridique pertinente" in oos_msg["content"]
        assert oos_msg["sources"] == []

        # 9. Benchmark d'évaluation scientifique du RAG (appel direct au moteur)
        eval_json = evaluate_rag_system(top_k=3)
        print("EVAL_METRICS:", eval_json)
        assert "recall_at_3" in eval_json
        assert "mrr" in eval_json
        assert eval_json["recall_at_3"] >= 0.6
