// ============================================================================
// CONTRATS DE DONNÉES TYPESCRIPT DE LIBRA
// ----------------------------------------------------------------------------
// En TypeScript, une "interface" décrit la forme exacte d'un objet JSON.
// Cela permet à l'éditeur de détecter les erreurs (fautes de frappe, champs
// manquants) AVANT même de lancer le site web dans le navigateur.
// ============================================================================

/** Représente l'utilisateur connecté (avocat, magistrat, juriste, assistant). */
export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: string;
}

/** Réponse renvoyée par l'API lors de la connexion ou de l'inscription. */
export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

/** Dossier judiciaire permettant de regrouper pièces et conversations. */
export interface LegalCase {
  id: number;
  title: string;
  jurisdiction: string;
  reference: string;
  description: string;
  created_at: string;
}

/** Résumé d'une conversation affiché dans l'historique de la barre latérale. */
export interface ConversationSummary {
  id: number;
  title: string;
  case_id: number | null;
  created_at: string;
  updated_at: string;
}

/** Source juridique ou documentaire citée à l'appui d'une réponse RAG. */
export interface SourceCitation {
  source_name: string;
  source_type: string;
  excerpt: string;
  similarity_score: number;
}

/** Risque identifié lors de l'analyse d'un dossier juridique. */
export interface RiskItem {
  category: string;
  description: string;
  justification: string;
  gravity: 'Élevé' | 'Moyen' | 'Faible' | string;
}

/** Recommandation argumentée et sourcée proposée par LIBRA. */
export interface RecommendationItem {
  title: string;
  action: string;
  legal_basis: string;
}

/** Structure complète d'une analyse juridique rendue dans le chat. */
export interface StructuredLegalAnalysis {
  dispute_nature: string;
  legal_qualification: string;
  legal_questions: string[];
  applicable_texts: string[];
  facts_vs_law: string;
  arguments_for: string[];
  arguments_against: string[];
  risks: RiskItem[];
  recommendations: RecommendationItem[];
  missing_information: string[];
  contradictions: string[];
}

/** Un message dans une conversation (utilisateur ou assistant LIBRA). */
export interface ChatMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  structured_analysis?: StructuredLegalAnalysis | null;
  sources?: SourceCitation[];
  created_at: string;
}

/** Document importé et traité par le pipeline documentaire + NLP. */
export interface LegalDocument {
  id: number;
  filename: string;
  file_type: string;
  case_id: number | null;
  used_ocr: boolean;
  summary: string;
  extracted_entities: {
    dates: string[];
    amounts: string[];
    legal_references: string[];
    parties_and_orgs: string[];
    document_category: string;
  };
  chunk_count: number;
  created_at: string;
}

/** Analyse juridique sauvegardée pour consultation ultérieure. */
export interface SavedAnalysis {
  id: number;
  title: string;
  case_id: number | null;
  /** Conversation d'origine de l'analyse (null si elle n'est liée à aucun fil). */
  conversation_id: number | null;
  summary: string;
  analysis_data: StructuredLegalAnalysis;
  created_at: string;
}

/** Texte officiel de la bibliothèque juridique (Mali & OHADA). */
export interface LegalLibraryItem {
  id: string;
  title: string;
  jurisdiction: string;
  category: string;
  reference: string;
  content: string;
}
