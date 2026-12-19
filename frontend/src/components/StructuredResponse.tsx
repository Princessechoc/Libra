// ============================================================================
// COMPOSANT D'AFFICHAGE STRUCTURÉ DES RÉPONSES JURIDIQUES
// ----------------------------------------------------------------------------
// Affiche dans le fil de conversation :
// 1. Le texte explicatif généré par LIBRA.
// 2. Si présent, l'analyse juridique complète sous forme de sections et tableaux :
//    - Qualification juridique & nature du litige
//    - Arguments favorables / défavorables
//    - Cartographie des risques avec niveau de gravité (Élevé / Moyen / Faible)
//    - Recommandations sourcées et informations manquantes
// 3. Les sources juridiques et documentaires retrouvées par le RAG.
// ============================================================================

import React from 'react';
import { AlertTriangle, BookMarked, BookmarkPlus, CheckCircle2, Scale } from 'lucide-react';
import type { ChatMessage, StructuredLegalAnalysis } from '../types/libra';

interface StructuredResponseProps {
  message: ChatMessage;
  onSaveAnalysis?: (analysis: StructuredLegalAnalysis, summary: string) => void;
}

/** Retourne la classe CSS de couleur correspondant au niveau de gravité d'un risque. */
function getGravityBadgeClass(gravity: string): string {
  const normalized = gravity.toLowerCase();
  if (normalized.includes('élev') || normalized.includes('elev') || normalized.includes('crit')) {
    return 'libra-badge eleve';
  }
  if (normalized.includes('moy')) {
    return 'libra-badge moyen';
  }
  return 'libra-badge faible';
}

export const StructuredResponse: React.FC<StructuredResponseProps> = ({
  message,
  onSaveAnalysis,
}) => {
  const analysis = message.structured_analysis;

  return (
    <div className="libra-bubble">
      {/* Texte principal de réponse (conserve les sauts de ligne) */}
      <div style={{ whiteSpace: 'pre-wrap' }}>{message.content}</div>

      {/* Bloc d'analyse structurée lorsque LIBRA a produit une étude de dossier */}
      {analysis && (
        <div className="libra-structured-block">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
            <h4 style={{ margin: 0 }}>
              <Scale size={16} /> Analyse juridique structurée
            </h4>
            {onSaveAnalysis && (
              <button
                type="button"
                className="libra-icon-btn"
                onClick={() => onSaveAnalysis(analysis, analysis.dispute_nature)}
                title="Enregistrer cette analyse dans Mes analyses"
              >
                <BookmarkPlus size={14} /> Enregistrer l'analyse
              </button>
            )}
          </div>

          {/* Tableau récapitulatif : Nature, Qualification, Faits vs Droit */}
          <table className="libra-table">
            <tbody>
              <tr>
                <th style={{ width: '28%' }}>Nature du litige</th>
                <td>{analysis.dispute_nature}</td>
              </tr>
              <tr>
                <th>Qualification juridique</th>
                <td>{analysis.legal_qualification}</td>
              </tr>
              <tr>
                <th>Questions juridiques</th>
                <td>
                  <ul style={{ paddingLeft: 18 }}>
                    {analysis.legal_questions.map((q, idx) => (
                      <li key={idx}>{q}</li>
                    ))}
                  </ul>
                </td>
              </tr>
              <tr>
                <th>Textes potentiellement applicables</th>
                <td>
                  <ul style={{ paddingLeft: 18 }}>
                    {analysis.applicable_texts.map((t, idx) => (
                      <li key={idx}>{t}</li>
                    ))}
                  </ul>
                </td>
              </tr>
              <tr>
                <th>Comparaison faits / droit</th>
                <td>{analysis.facts_vs_law}</td>
              </tr>
            </tbody>
          </table>

          {/* Arguments pour / contre */}
          <div className="libra-grid-2" style={{ marginTop: 12 }}>
            <div className="libra-card" style={{ padding: 12 }}>
              <strong style={{ fontSize: '0.84rem', color: '#216346' }}>
                Arguments favorables
              </strong>
              <ul style={{ paddingLeft: 18, fontSize: '0.84rem', marginTop: 6 }}>
                {analysis.arguments_for.map((arg, idx) => (
                  <li key={idx}>{arg}</li>
                ))}
              </ul>
            </div>
            <div className="libra-card" style={{ padding: 12 }}>
              <strong style={{ fontSize: '0.84rem', color: '#9B2242' }}>
                Arguments défavorables / Objections
              </strong>
              <ul style={{ paddingLeft: 18, fontSize: '0.84rem', marginTop: 6 }}>
                {analysis.arguments_against.map((arg, idx) => (
                  <li key={idx}>{arg}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Cartographie des risques */}
          {analysis.risks.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <h4>
                <AlertTriangle size={16} /> Cartographie des risques
              </h4>
              <table className="libra-table">
                <thead>
                  <tr>
                    <th>Catégorie</th>
                    <th>Risque identifié</th>
                    <th>Justification</th>
                    <th>Gravité</th>
                  </tr>
                </thead>
                <tbody>
                  {analysis.risks.map((risk, idx) => (
                    <tr key={idx}>
                      <td><strong>{risk.category}</strong></td>
                      <td>{risk.description}</td>
                      <td>{risk.justification}</td>
                      <td>
                        <span className={getGravityBadgeClass(risk.gravity)}>
                          {risk.gravity}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Recommandations sourcées */}
          {analysis.recommendations.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <h4>
                <CheckCircle2 size={16} /> Recommandations juridiques
              </h4>
              <table className="libra-table">
                <thead>
                  <tr>
                    <th>Piste / Action</th>
                    <th>Détail opérationnel</th>
                    <th>Base légale / Source</th>
                  </tr>
                </thead>
                <tbody>
                  {analysis.recommendations.map((rec, idx) => (
                    <tr key={idx}>
                      <td><strong>{rec.title}</strong></td>
                      <td>{rec.action}</td>
                      <td>{rec.legal_basis}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Contradictions & Informations manquantes */}
          {(analysis.contradictions.length > 0 || analysis.missing_information.length > 0) && (
            <div className="libra-grid-2" style={{ marginTop: 12 }}>
              {analysis.contradictions.length > 0 && (
                <div className="libra-card" style={{ padding: 12 }}>
                  <strong style={{ fontSize: '0.84rem' }}>Contradictions détectées</strong>
                  <ul style={{ paddingLeft: 18, fontSize: '0.83rem', marginTop: 6 }}>
                    {analysis.contradictions.map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                </div>
              )}
              {analysis.missing_information.length > 0 && (
                <div className="libra-card" style={{ padding: 12 }}>
                  <strong style={{ fontSize: '0.84rem' }}>Pièces / Informations manquantes</strong>
                  <ul style={{ paddingLeft: 18, fontSize: '0.83rem', marginTop: 6 }}>
                    {analysis.missing_information.map((m, idx) => (
                      <li key={idx}>{m}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Sources retrouvées par le moteur RAG */}
      {message.sources && message.sources.length > 0 && (
        <div className="libra-structured-block">
          <h4>
            <BookMarked size={15} /> Sources vérifiées (RAG)
          </h4>
          <div>
            {message.sources.map((src, idx) => (
              <div
                key={idx}
                className="libra-source-chip"
                title={src.excerpt}
              >
                <span>{src.source_name}</span>
                <span style={{ opacity: 0.75 }}>
                  ({Math.round(src.similarity_score * 100)}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
