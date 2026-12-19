// ============================================================================
// COMPOSANT PRINCIPAL DE L'APPLICATION LIBRA (App.tsx)
// ----------------------------------------------------------------------------
// Orchestre l'ensemble de l'expérience utilisateur :
// - Vérification de l'authentification au démarrage (useEffect).
// - Gestion des conversations multiples et de l'historique.
// - Envoi de questions juridiques ou de demandes d'analyse de dossier.
// - Import rapide de documents directement depuis la barre de saisie du chat.
// - Navigation contextuelle : activer un dossier, importer un document ou ouvrir
//   une analyse enregistrée ramène directement dans le chat sur ce sujet.
// ============================================================================

import React, { useEffect, useRef, useState } from 'react';
import { FolderOpen, Paperclip, Scale, Send, Sparkles } from 'lucide-react';
import { AuthScreen } from './components/AuthScreen';
import { LibraLogo } from './components/LibraLogo';
import { ActiveTab, Sidebar } from './components/Sidebar';
import { StructuredResponse } from './components/StructuredResponse';
import {
  AnalysesPanel,
  CasesPanel,
  DocumentsPanel,
  LibraryPanel,
} from './pages/WorkspacePanels';
import {
  createConversation,
  deleteConversation,
  fetchCurrentUser,
  getStoredToken,
  listCases,
  listConversations,
  listDocuments,
  listLibraryTexts,
  listMessages,
  listSavedAnalyses,
  openAnalysisConversation,
  openContextConversation,
  saveAnalysis,
  sendChatMessage,
  setStoredToken,
  uploadDocument,
} from './services/api';
import type {
  AuthResponse,
  ChatMessage,
  ConversationSummary,
  LegalCase,
  LegalDocument,
  LegalLibraryItem,
  SavedAnalysis,
  StructuredLegalAnalysis,
  UserProfile,
} from './types/libra';

// Suggestions pédagogiques et métiers affichées sur l'écran d'accueil.
const SUGGESTIONS = [
  {
    tag: 'Procédure OHADA',
    text: "Quelles sont les conditions pour obtenir une ordonnance d'injonction de payer selon l'AUPSRVE ?",
  },
  {
    tag: 'Droit Commercial (AUDCG)',
    text: 'Quelles sont les règles de prescription et de rupture du bail à usage professionnel dans l’espace OHADA ?',
  },
  {
    tag: 'Droit du Travail (Mali)',
    text: 'Analyse les risques procéduraux d’un licenciement pour faute lourde sans entretien préalable au Mali.',
  },
  {
    tag: 'Analyse de dossier',
    text: 'Identifie les faits, les risques juridiques et les pièces manquantes à partir des documents de mon dossier.',
  },
];

export function App() {
  // États d'authentification
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecking, setAuthChecking] = useState(true);

  // États de navigation et de données
  const [activeTab, setActiveTab] = useState<ActiveTab>('chat');
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [cases, setCases] = useState<LegalCase[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<number | null>(null);
  const [documents, setDocuments] = useState<LegalDocument[]>([]);
  const [analyses, setAnalyses] = useState<SavedAnalysis[]>([]);
  const [libraryItems, setLibraryItems] = useState<LegalLibraryItem[]>([]);

  // États de la barre de saisie du chat
  const [inputText, setInputText] = useState('');
  const [analysisMode, setAnalysisMode] = useState<'chat' | 'analysis'>('chat');
  const [sending, setSending] = useState(false);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);

  // Référence DOM pour défiler automatiquement vers le dernier message.
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  /** Charge toutes les données de l'utilisateur connecté depuis le backend. */
  async function loadUserData() {
    const [convs, userCases, userDocs, saved, lib] = await Promise.all([
      listConversations(),
      listCases(),
      listDocuments(),
      listSavedAnalyses(),
      listLibraryTexts(),
    ]);
    setConversations(convs);
    setCases(userCases);
    setDocuments(userDocs);
    setAnalyses(saved);
    setLibraryItems(lib);
    if (convs.length > 0 && activeConversationId === null) {
      setActiveConversationId(convs[0].id);
      const msgs = await listMessages(convs[0].id);
      setMessages(msgs);
    }
  }

  // useEffect s'exécute une fois au montage du composant pour restaurer la session JWT.
  useEffect(() => {
    async function restoreSession() {
      const token = getStoredToken();
      if (!token) {
        setAuthChecking(false);
        return;
      }
      try {
        const profile = await fetchCurrentUser();
        setUser(profile);
        await loadUserData();
      } catch {
        setStoredToken(null);
      } finally {
        setAuthChecking(false);
      }
    }
    restoreSession();
  }, []);

  // Défilement doux vers le bas dès qu'un nouveau message apparaît.
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  async function handleAuthenticated(auth: AuthResponse) {
    setStoredToken(auth.access_token);
    setUser(auth.user);
    await loadUserData();
  }

  function handleLogout() {
    setStoredToken(null);
    setUser(null);
    setConversations([]);
    setMessages([]);
    setActiveConversationId(null);
  }

  /** Affiche une conversation dans le chat (liste à jour, messages chargés, onglet Chat). */
  async function showConversation(conv: ConversationSummary) {
    const [convs, msgs] = await Promise.all([listConversations(), listMessages(conv.id)]);
    setConversations(convs);
    setActiveConversationId(conv.id);
    setMessages(msgs);
    setActiveTab('chat');
  }

  /** Exécute une action qui doit finir dans le chat ; en cas d'échec, l'erreur s'affiche dans le chat. */
  async function goToChatAfter(action: () => Promise<ConversationSummary>) {
    setStatusNotice(null);
    try {
      await showConversation(await action());
    } catch (err) {
      setStatusNotice(err instanceof Error ? err.message : "Impossible d'ouvrir le chat.");
      setActiveTab('chat');
    }
  }

  /** « Activer ce dossier dans le chat » : active le dossier et ouvre sa conversation. */
  async function handleActivateCase(caseId: number) {
    setSelectedCaseId(caseId);
    await goToChatAfter(() => openContextConversation('case', caseId));
  }

  /** Après un import depuis « Mes documents » : le chat s'ouvre sur ce document. */
  async function handleDocumentUploaded(doc: LegalDocument) {
    setDocuments((prev) => [doc, ...prev]);
    await goToChatAfter(() => openContextConversation('document', doc.id));
  }

  /** Bouton « Discuter de ce document » d'un document déjà importé. */
  async function handleOpenDocument(doc: LegalDocument) {
    await goToChatAfter(() => openContextConversation('document', doc.id));
  }

  /** Clic sur une analyse enregistrée : ouvre la conversation correspondante. */
  async function handleOpenAnalysis(analysis: SavedAnalysis) {
    await goToChatAfter(async () => {
      const conv = await openAnalysisConversation(analysis.id);
      setAnalyses((prev) =>
        prev.map((a) => (a.id === analysis.id ? { ...a, conversation_id: conv.id } : a))
      );
      return conv;
    });
  }

  async function handleNewChat() {
    const conv = await createConversation('Nouvelle consultation juridique', selectedCaseId);
    setConversations((prev) => [conv, ...prev]);
    setActiveConversationId(conv.id);
    setMessages([]);
    setActiveTab('chat');
  }

  async function handleSelectConversation(id: number) {
    setActiveConversationId(id);
    setActiveTab('chat');
    const msgs = await listMessages(id);
    setMessages(msgs);
  }

  async function handleDeleteConversation(id: number) {
    await deleteConversation(id);
    const remaining = conversations.filter((c) => c.id !== id);
    setConversations(remaining);
    if (activeConversationId === id) {
      setActiveConversationId(remaining[0]?.id ?? null);
      setMessages(remaining[0] ? await listMessages(remaining[0].id) : []);
    }
  }

  /** Envoie la question de l'utilisateur à LIBRA et affiche la réponse RAG structurée. */
  async function handleSendMessage(customPrompt?: string) {
    const content = (customPrompt ?? inputText).trim();
    if (!content || sending) return;

    setSending(true);
    setStatusNotice(null);
    try {
      let targetConvId = activeConversationId;
      if (targetConvId === null) {
        const newConv = await createConversation(content.slice(0, 48), selectedCaseId);
        setConversations((prev) => [newConv, ...prev]);
        targetConvId = newConv.id;
        setActiveConversationId(targetConvId);
      }

      if (!customPrompt) setInputText('');

      const result = await sendChatMessage(targetConvId, content, analysisMode, selectedCaseId);
      setMessages((prev) => [...prev, result.user_message, result.assistant_message]);

      // Actualise la liste des conversations pour refléter le nouveau titre éventuel.
      const updatedConvs = await listConversations();
      setConversations(updatedConvs);
    } catch (err) {
      setStatusNotice(err instanceof Error ? err.message : "Erreur lors de l'envoi.");
    } finally {
      setSending(false);
    }
  }

  /** Permet d'importer un document directement depuis le bouton trombone du chat. */
  async function handleQuickUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setStatusNotice(`Traitement et indexation RAG de "${file.name}" en cours...`);
    try {
      const doc = await uploadDocument(file, selectedCaseId);
      setDocuments((prev) => [doc, ...prev]);
      // LIBRA présente le document dans la conversation en cours (ou en ouvre une nouvelle).
      await showConversation(await openContextConversation('document', doc.id, activeConversationId));
      setStatusNotice(null);
    } catch (err) {
      setStatusNotice(err instanceof Error ? err.message : "Échec de l'import.");
    } finally {
      e.target.value = '';
    }
  }

  async function handleSaveAnalysis(analysis: StructuredLegalAnalysis, summary: string) {
    const saved = await saveAnalysis(
      `Analyse : ${summary.slice(0, 60)}`,
      summary,
      analysis,
      selectedCaseId,
      activeConversationId
    );
    setAnalyses((prev) => [saved, ...prev]);
    setStatusNotice('Analyse enregistrée dans "Analyses enregistrées".');
  }

  if (authChecking) {
    return (
      <div className="libra-auth-overlay">
        <div className="libra-auth-card" style={{ alignItems: 'center' }}>
          <LibraLogo size={48} />
          <p>Chargement de votre espace sécurisé LIBRA...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />;
  }

  const activeCase = cases.find((c) => c.id === selectedCaseId) || null;

  return (
    <div className="libra-layout">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        conversations={conversations}
        activeConversationId={activeConversationId}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        user={user}
        onLogout={handleLogout}
      />

      <main className="libra-main">
        {/* Barre supérieure indiquant la vue courante et le dossier actif */}
        <header className="libra-topbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <Scale size={18} color="#B9788A" />
            <strong>
              {activeTab === 'chat' && 'Assistant conversationnel LIBRA'}
              {activeTab === 'cases' && 'Mes dossiers judiciaires'}
              {activeTab === 'documents' && 'Mes documents & Extraction NLP/OCR'}
              {activeTab === 'analyses' && 'Analyses enregistrées'}
              {activeTab === 'library' && 'Bibliothèque juridique Mali & OHADA'}
            </strong>
          </div>

          {activeCase && (
            <span className="libra-dossier-pill">
              <FolderOpen size={14} /> Dossier actif : {activeCase.title}
            </span>
          )}
        </header>

        {/* Bandeau déontologique permanent */}
        <div className="libra-disclaimer-banner">
          LIBRA est un assistant d'aide à la décision juridique (Mali &amp; OHADA). Il vérifie ses sources, ne rend jamais de jugement et ne se substitue pas à l'avocat ou au magistrat.
        </div>

        {/* Contenu central selon l'onglet sélectionné */}
        <div className="libra-chat-scroll">
          {activeTab === 'chat' && (
            <div className="libra-chat-container">
              {messages.length === 0 ? (
                <div className="libra-welcome">
                  <LibraLogo size={68} />
                  <h1>Bienvenue sur LIBRA</h1>
                  <p>
                    Posez vos questions de droit malien ou OHADA, importez vos pièces
                    (PDF, DOCX, TXT ou scans OCR) et obtenez une analyse juridique
                    structurée, sourcée et accompagnée d'une cartographie des risques.
                  </p>
                  <div className="libra-suggestions-grid">
                    {SUGGESTIONS.map((s, idx) => (
                      <button
                        key={idx}
                        type="button"
                        className="libra-suggestion-card"
                        onClick={() => handleSendMessage(s.text)}
                      >
                        <span className="libra-suggestion-tag">{s.tag}</span>
                        <span style={{ fontSize: '0.88rem' }}>{s.text}</span>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((msg) => (
                  <div key={msg.id} className={`libra-message ${msg.role}`}>
                    {msg.role === 'user' ? (
                      <div className="libra-bubble">{msg.content}</div>
                    ) : (
                      <StructuredResponse
                        message={msg}
                        onSaveAnalysis={handleSaveAnalysis}
                      />
                    )}
                  </div>
                ))
              )}
              <div ref={chatEndRef} />
            </div>
          )}

          {activeTab === 'cases' && (
            <CasesPanel
              cases={cases}
              selectedCaseId={selectedCaseId}
              onActivateCase={handleActivateCase}
              onDeactivateCase={() => setSelectedCaseId(null)}
              onCaseCreated={(c) => setCases((prev) => [c, ...prev])}
            />
          )}

          {activeTab === 'documents' && (
            <DocumentsPanel
              documents={documents}
              cases={cases}
              onDocumentUploaded={handleDocumentUploaded}
              onOpenDocument={handleOpenDocument}
            />
          )}

          {activeTab === 'analyses' && (
            <AnalysesPanel analyses={analyses} onOpenAnalysis={handleOpenAnalysis} />
          )}

          {activeTab === 'library' && <LibraryPanel initialItems={libraryItems} />}
        </div>

        {/* Barre de saisie conversationnelle affichée uniquement dans l'onglet Chat */}
        {activeTab === 'chat' && (
          <div className="libra-composer-wrapper">
            <div className="libra-composer">
              {statusNotice && (
                <div style={{ fontSize: '0.8rem', color: 'var(--libra-vieux-rose)' }}>
                  {statusNotice}
                </div>
              )}
              <textarea
                placeholder="Posez votre question juridique ou décrivez une situation à analyser..."
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSendMessage();
                  }
                }}
              />
              <div className="libra-composer-controls">
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                  <label className="libra-icon-btn" style={{ cursor: 'pointer' }}>
                    <Paperclip size={15} /> Importer un document
                    <input
                      type="file"
                      accept=".pdf,.docx,.txt,.png,.jpg,.jpeg"
                      style={{ display: 'none' }}
                      onChange={handleQuickUpload}
                    />
                  </label>

                  <button
                    type="button"
                    className="libra-icon-btn"
                    onClick={() =>
                      setAnalysisMode(analysisMode === 'chat' ? 'analysis' : 'chat')
                    }
                    style={{
                      backgroundColor:
                        analysisMode === 'analysis' ? 'var(--libra-champagne)' : undefined,
                    }}
                  >
                    <Sparkles size={15} />
                    {analysisMode === 'analysis'
                      ? 'Mode : Analyse juridique & Risques'
                      : 'Mode : Question conversationnelle'}
                  </button>
                </div>

                <button
                  type="button"
                  className="libra-send-btn"
                  onClick={() => handleSendMessage()}
                  disabled={sending || !inputText.trim()}
                >
                  <Send size={15} /> {sending ? 'Analyse...' : 'Envoyer'}
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
