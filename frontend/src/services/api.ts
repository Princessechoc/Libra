// ============================================================================
// SERVICE DE COMMUNICATION HTTP AVEC LE BACKEND FASTAPI (API REST)
// ----------------------------------------------------------------------------
// Ce module centralise tous les appels "fetch" vers notre serveur Python.
// Pourquoi centraliser ici ?
// - Évite de répéter l'URL "/api/..." et les en-têtes d'authentification (JWT)
//   dans chaque composant React.
// - Facilite le débogage : toutes les requêtes passent par la fonction request().
// ============================================================================

import type {
  AuthResponse,
  ChatMessage,
  ConversationSummary,
  LegalCase,
  LegalDocument,
  LegalLibraryItem,
  SavedAnalysis,
  UserProfile,
} from '../types/libra';

// Préfixe commun de toutes les routes du backend FastAPI.
const API_BASE = '/api';

// Clé utilisée pour stocker le jeton JWT dans le navigateur (localStorage).
const TOKEN_STORAGE_KEY = 'libra_jwt_token';

/** Récupère le jeton JWT mémorisé localement (ou null si l'utilisateur n'est pas connecté). */
export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

/** Enregistre ou supprime le jeton JWT dans le navigateur. */
export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

/**
 * Fonction générique asynchrone (async/await) pour interroger l'API REST.
 *
 * Paramètres :
 * - path : chemin de l'endpoint (ex. "/conversations")
 * - options : méthode HTTP (GET, POST, DELETE) et corps JSON éventuel
 *
 * Retour :
 * - Promesse contenant la réponse JSON typée <T>.
 */
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  // Récupération du jeton JWT pour prouver l'identité auprès du backend.
  const token = getStoredToken();

  // Construction des en-têtes HTTP.
  const headers = new Headers(options.headers || {});
  if (token) {
    // Format standard Bearer : "Authorization: Bearer <token>"
    headers.set('Authorization', `Bearer ${token}`);
  }
  // Si le corps n'est pas un formulaire fichier (FormData), on envoie du JSON.
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  // Envoi effectif de la requête réseau vers FastAPI.
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  // Gestion propre des erreurs HTTP (401 non autorisé, 400 erreur de saisie, 500 serveur).
  if (!response.ok) {
    let detail =
      response.status >= 500
        ? 'Erreur serveur (HTTP 500) : vérifiez que le backend FastAPI est bien démarré sur le port 8000.'
        : `Erreur HTTP ${response.status}`;
    try {
      const errorJson = await response.json();
      detail = errorJson.detail || detail;
    } catch {
      // Si la réponse n'est pas du JSON valide (ex. erreur proxy Vite), on garde le message explicite.
    }
    throw new Error(detail);
  }

  // Pour les réponses sans contenu (ex. HTTP 204 après suppression).
  if (response.status === 204) {
    return undefined as T;
  }

  // Conversion du texte JSON reçu en objet TypeScript.
  return response.json() as Promise<T>;
}

// ============================================================================
// 1. AUTHENTIFICATION & UTILISATEUR
// ============================================================================

export async function registerUser(
  email: string,
  password: string,
  full_name: string,
  role: string
): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, full_name, role }),
  });
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export async function fetchCurrentUser(): Promise<UserProfile> {
  return request<UserProfile>('/auth/me');
}

// ============================================================================
// 2. CONVERSATIONS & MESSAGES
// ============================================================================

export async function listConversations(): Promise<ConversationSummary[]> {
  return request<ConversationSummary[]>('/conversations');
}

export async function createConversation(
  title = 'Nouvelle consultation juridique',
  case_id: number | null = null
): Promise<ConversationSummary> {
  return request<ConversationSummary>('/conversations', {
    method: 'POST',
    body: JSON.stringify({ title, case_id }),
  });
}

/**
 * Ouvre le chat sur un dossier ou un document : le serveur renvoie la conversation
 * (créée ou retrouvée) qui contient déjà le message de présentation de LIBRA.
 */
export async function openContextConversation(
  kind: 'case' | 'document',
  targetId: number,
  conversationId: number | null = null
): Promise<ConversationSummary> {
  return request<ConversationSummary>('/conversations/open-context', {
    method: 'POST',
    body: JSON.stringify({ kind, target_id: targetId, conversation_id: conversationId }),
  });
}

export async function deleteConversation(conversationId: number): Promise<void> {
  return request<void>(`/conversations/${conversationId}`, {
    method: 'DELETE',
  });
}

export async function listMessages(conversationId: number): Promise<ChatMessage[]> {
  return request<ChatMessage[]>(`/conversations/${conversationId}/messages`);
}

export async function sendChatMessage(
  conversationId: number,
  content: string,
  mode: 'chat' | 'analysis' = 'chat',
  case_id: number | null = null
): Promise<{ user_message: ChatMessage; assistant_message: ChatMessage }> {
  return request(`/conversations/${conversationId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ content, mode, case_id }),
  });
}

// ============================================================================
// 3. DOSSIERS & DOCUMENTS (UPLOAD + OCR + NLP)
// ============================================================================

export async function listCases(): Promise<LegalCase[]> {
  return request<LegalCase[]>('/cases');
}

export async function createCase(
  title: string,
  jurisdiction: string,
  reference: string,
  description: string
): Promise<LegalCase> {
  return request<LegalCase>('/cases', {
    method: 'POST',
    body: JSON.stringify({ title, jurisdiction, reference, description }),
  });
}

export async function listDocuments(): Promise<LegalDocument[]> {
  return request<LegalDocument[]>('/documents');
}

export async function uploadDocument(
  file: File,
  caseId: number | null = null
): Promise<LegalDocument> {
  // FormData permet d'envoyer un fichier binaire (PDF, DOCX, image) au serveur.
  const formData = new FormData();
  formData.append('file', file);
  if (caseId !== null) {
    formData.append('case_id', String(caseId));
  }
  return request<LegalDocument>('/documents/upload', {
    method: 'POST',
    body: formData,
  });
}

// ============================================================================
// 4. ANALYSES ENREGISTRÉES & BIBLIOTHÈQUE JURIDIQUE
// ============================================================================

export async function listSavedAnalyses(): Promise<SavedAnalysis[]> {
  return request<SavedAnalysis[]>('/analyses');
}

export async function saveAnalysis(
  title: string,
  summary: string,
  analysis_data: SavedAnalysis['analysis_data'],
  case_id: number | null = null,
  conversation_id: number | null = null
): Promise<SavedAnalysis> {
  return request<SavedAnalysis>('/analyses', {
    method: 'POST',
    body: JSON.stringify({ title, summary, analysis_data, case_id, conversation_id }),
  });
}

/** Renvoie la conversation liée à une analyse enregistrée (créée si elle n'existe pas). */
export async function openAnalysisConversation(analysisId: number): Promise<ConversationSummary> {
  return request<ConversationSummary>(`/analyses/${analysisId}/conversation`, {
    method: 'POST',
  });
}

export async function listLibraryTexts(query = ''): Promise<LegalLibraryItem[]> {
  const qs = query ? `?q=${encodeURIComponent(query)}` : '';
  return request<LegalLibraryItem[]>(`/library${qs}`);
}
