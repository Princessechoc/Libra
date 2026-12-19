// ============================================================================
// PANNEAUX SECONDAIRES DE L'ESPACE DE TRAVAIL LIBRA
// ----------------------------------------------------------------------------
// Regroupe les 4 vues de gestion accessibles depuis la barre latérale :
// 1. Mes dossiers (création et suivi de dossiers judiciaires Mali / OHADA)
// 2. Mes documents (import PDF/DOCX/TXT/Images + visualisation NLP & OCR)
// 3. Analyses enregistrées (consultation des analyses sauvegardées)
//
// Chaque action (activer un dossier, importer un document, ouvrir une analyse)
// ramène l'utilisateur dans le chat, sur le sujet concerné.
// 4. Bibliothèque juridique (recherche dans les lois maliennes & Actes OHADA)
// ============================================================================

import React, { useState } from 'react';
import { BookOpen, FileText, FolderPlus, MessageSquare, Search, ShieldCheck, Upload } from 'lucide-react';
import type {
  LegalCase,
  LegalDocument,
  LegalLibraryItem,
  SavedAnalysis,
} from '../types/libra';
import { createCase, listLibraryTexts, uploadDocument } from '../services/api';

// ============================================================================
// 1. PANNEAU "MES DOSSIERS"
// ============================================================================
interface CasesPanelProps {
  cases: LegalCase[];
  selectedCaseId: number | null;
  /** Active le dossier puis ouvre le chat sur ce dossier. */
  onActivateCase: (id: number) => void;
  /** Désactive le dossier actif. */
  onDeactivateCase: () => void;
  onCaseCreated: (newCase: LegalCase) => void;
}

export const CasesPanel: React.FC<CasesPanelProps> = ({
  cases,
  selectedCaseId,
  onActivateCase,
  onDeactivateCase,
  onCaseCreated,
}) => {
  const [title, setTitle] = useState('');
  const [jurisdiction, setJurisdiction] = useState('Mali / OHADA');
  const [reference, setReference] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    setLoading(true);
    try {
      const created = await createCase(title, jurisdiction, reference, description);
      onCaseCreated(created);
      setTitle('');
      setReference('');
      setDescription('');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="libra-panel">
      <div className="libra-card">
        <h3 style={{ marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
          <FolderPlus size={19} /> Créer un nouveau dossier judiciaire
        </h3>
        <form onSubmit={handleCreate} style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div className="libra-grid-2">
            <input
              className="libra-input"
              placeholder="Intitulé du dossier (ex. Litige commercial SARL Bamako)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
            <input
              className="libra-input"
              placeholder="Référence RG / Cabinet (ex. RG-2026-014)"
              value={reference}
              onChange={(e) => setReference(e.target.value)}
            />
          </div>
          <select
            className="libra-select"
            value={jurisdiction}
            onChange={(e) => setJurisdiction(e.target.value)}
          >
            <option value="Mali / OHADA">Mali &amp; Espace OHADA</option>
            <option value="Droit Malien">Droit national du Mali</option>
            <option value="OHADA (CCJA)">Droit uniforme OHADA / CCJA</option>
          </select>
          <textarea
            className="libra-input"
            rows={2}
            placeholder="Résumé des faits ou contexte du dossier..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <div>
            <button type="submit" className="libra-send-btn" disabled={loading}>
              {loading ? 'Création...' : 'Créer le dossier'}
            </button>
          </div>
        </form>
      </div>

      <div className="libra-grid-2">
        {cases.map((c) => (
          <div key={c.id} className="libra-card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <strong>{c.title}</strong>
              <span className="libra-dossier-pill">{c.jurisdiction}</span>
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--libra-vieux-rose)', marginTop: 4 }}>
              Référence : {c.reference || 'Non renseignée'}
            </p>
            <p style={{ fontSize: '0.86rem', marginTop: 8 }}>{c.description || 'Aucune description.'}</p>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 10 }}>
              <button
                type="button"
                className="libra-icon-btn"
                onClick={() => onActivateCase(c.id)}
              >
                {selectedCaseId === c.id
                  ? 'Dossier actif ✓ — ouvrir dans le chat'
                  : 'Activer ce dossier dans le chat'}
              </button>
              {selectedCaseId === c.id && (
                <button type="button" className="libra-icon-btn" onClick={onDeactivateCase}>
                  Désactiver
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

// ============================================================================
// 2. PANNEAU "MES DOCUMENTS"
// ============================================================================
interface DocumentsPanelProps {
  documents: LegalDocument[];
  cases: LegalCase[];
  /** Appelé après un import réussi : l'application ouvre alors le chat sur ce document. */
  onDocumentUploaded: (doc: LegalDocument) => void;
  onOpenDocument: (doc: LegalDocument) => void;
}

export const DocumentsPanel: React.FC<DocumentsPanelProps> = ({
  documents,
  cases,
  onDocumentUploaded,
  onOpenDocument,
}) => {
  const [selectedCase, setSelectedCase] = useState<string>('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const caseId = selectedCase ? Number(selectedCase) : null;
      const uploaded = await uploadDocument(file, caseId);
      onDocumentUploaded(uploaded);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'importation.");
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  }

  return (
    <div className="libra-panel">
      <div className="libra-card">
        <h3 style={{ marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
          <Upload size={19} /> Importer une pièce juridique (PDF, DOCX, TXT, Image scannée)
        </h3>
        <p style={{ fontSize: '0.86rem', color: 'var(--libra-prune-doux)', marginBottom: 10 }}>
          LIBRA lit votre pièce (avec OCR pour les scans), en extrait les dates, montants, références
          légales et parties, puis l'indexe pour pouvoir la citer dans ses réponses. Une fois le
          fichier importé, vous êtes redirigé(e) vers le chat où LIBRA vous présente le document.
        </p>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
          <select
            className="libra-select"
            value={selectedCase}
            onChange={(e) => setSelectedCase(e.target.value)}
          >
            <option value="">Sans dossier spécifique</option>
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <label className="libra-send-btn" style={{ cursor: 'pointer' }}>
            <Upload size={15} /> {uploading ? 'Analyse NLP & OCR en cours...' : 'Choisir un fichier'}
            <input
              type="file"
              accept=".pdf,.docx,.txt,.png,.jpg,.jpeg"
              style={{ display: 'none' }}
              onChange={handleFileChange}
              disabled={uploading}
            />
          </label>
        </div>
        {error && (
          <p style={{ color: 'var(--libra-risque-eleve-txt)', marginTop: 8, fontSize: '0.85rem' }}>
            {error}
          </p>
        )}
      </div>

      {documents.map((doc) => (
        <div key={doc.id} className="libra-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
            <strong style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <FileText size={16} /> {doc.filename}
            </strong>
            <div style={{ display: 'flex', gap: 6 }}>
              <span className="libra-badge moyen">{doc.extracted_entities.document_category}</span>
              <span className="libra-badge faible">{doc.chunk_count} fragments RAG</span>
              {doc.used_ocr && <span className="libra-badge eleve">OCR appliqué</span>}
            </div>
          </div>
          <p style={{ fontSize: '0.86rem', marginTop: 8 }}>{doc.summary}</p>
          <div className="libra-grid-2" style={{ marginTop: 10, fontSize: '0.82rem' }}>
            <div>
              <strong>Dates détectées :</strong>{' '}
              {doc.extracted_entities.dates.join(', ') || 'Aucune'}
            </div>
            <div>
              <strong>Montants détectés :</strong>{' '}
              {doc.extracted_entities.amounts.join(', ') || 'Aucun'}
            </div>
            <div>
              <strong>Références légales :</strong>{' '}
              {doc.extracted_entities.legal_references.join(', ') || 'Aucune'}
            </div>
            <div>
              <strong>Parties / Organisations :</strong>{' '}
              {doc.extracted_entities.parties_and_orgs.join(', ') || 'Aucune'}
            </div>
          </div>
          <button
            type="button"
            className="libra-icon-btn"
            style={{ marginTop: 10 }}
            onClick={() => onOpenDocument(doc)}
          >
            <MessageSquare size={14} /> Discuter de ce document dans le chat
          </button>
        </div>
      ))}
    </div>
  );
};

// ============================================================================
// 3. PANNEAU "ANALYSES ENREGISTRÉES"
// ============================================================================
interface AnalysesPanelProps {
  analyses: SavedAnalysis[];
  /** Ouvre dans le chat la conversation liée à l'analyse choisie. */
  onOpenAnalysis: (analysis: SavedAnalysis) => void;
}

export const AnalysesPanel: React.FC<AnalysesPanelProps> = ({ analyses, onOpenAnalysis }) => {
  return (
    <div className="libra-panel">
      <div className="libra-card">
        <h3 style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <ShieldCheck size={19} /> Analyses juridiques enregistrées
        </h3>
        <p style={{ fontSize: '0.86rem', color: 'var(--libra-prune-doux)', marginTop: 4 }}>
          Retrouvez ici les qualifications juridiques, cartographies des risques et recommandations que vous avez sauvegardées. Cliquez sur une analyse pour rouvrir sa conversation dans le chat.
        </p>
      </div>
      {analyses.length === 0 && (
        <div className="libra-card">Aucune analyse enregistrée pour l'instant.</div>
      )}
      {analyses.map((item) => (
        <div
          key={item.id}
          className="libra-card"
          role="button"
          tabIndex={0}
          style={{ cursor: 'pointer' }}
          onClick={() => onOpenAnalysis(item)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              onOpenAnalysis(item);
            }
          }}
        >
          <strong>{item.title}</strong>
          <p style={{ fontSize: '0.86rem', marginTop: 6 }}>{item.summary}</p>
          <p style={{ fontSize: '0.82rem', color: 'var(--libra-vieux-rose)', marginTop: 6 }}>
            Qualification : {item.analysis_data.legal_qualification} —{' '}
            {item.analysis_data.risks.length} risque(s) identifié(s)
          </p>
          <span className="libra-icon-btn" style={{ marginTop: 10, display: 'inline-flex' }}>
            <MessageSquare size={14} /> Ouvrir dans le chat
          </span>
        </div>
      ))}
    </div>
  );
};

// ============================================================================
// 4. PANNEAU "BIBLIOTHÈQUE JURIDIQUE MALI & OHADA"
// ============================================================================
export const LibraryPanel: React.FC<{ initialItems: LegalLibraryItem[] }> = ({ initialItems }) => {
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<LegalLibraryItem[]>(initialItems);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const results = await listLibraryTexts(query);
    setItems(results);
  }

  return (
    <div className="libra-panel">
      <div className="libra-card">
        <h3 style={{ marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
          <BookOpen size={19} /> Bibliothèque juridique — Mali &amp; OHADA
        </h3>
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: 10 }}>
          <input
            className="libra-input"
            style={{ flex: 1 }}
            placeholder="Rechercher un article, un Acte uniforme (AUDCG, AUPSRVE...) ou une loi malienne..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" className="libra-send-btn">
            <Search size={15} /> Rechercher
          </button>
        </form>
      </div>

      {items.map((item) => (
        <div key={item.id} className="libra-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <strong>{item.title}</strong>
            <span className="libra-dossier-pill">{item.jurisdiction}</span>
          </div>
          <div style={{ fontSize: '0.8rem', color: 'var(--libra-vieux-rose)', marginTop: 4 }}>
            {item.category} — {item.reference}
          </div>
          <p style={{ fontSize: '0.88rem', marginTop: 8, whiteSpace: 'pre-wrap' }}>
            {item.content}
          </p>
        </div>
      ))}
    </div>
  );
};
