// ============================================================================
// BARRE LATÉRALE DE NAVIGATION (SIDEBAR)
// ----------------------------------------------------------------------------
// Reproduit l'organisation demandée dans le cahier des charges :
// - Nouveau chat
// - Historique des conversations
// - Mes dossiers
// - Mes documents
// - Analyses enregistrées
// - Bibliothèque juridique
// ============================================================================

import React from 'react';
import {
  BookOpen,
  FileText,
  FolderOpen,
  History,
  LogOut,
  MessageSquarePlus,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import type { ConversationSummary, UserProfile } from '../types/libra';
import { LibraLogo } from './LibraLogo';

export type ActiveTab =
  | 'chat'
  | 'cases'
  | 'documents'
  | 'analyses'
  | 'library';

interface SidebarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  conversations: ConversationSummary[];
  activeConversationId: number | null;
  onNewChat: () => void;
  onSelectConversation: (id: number) => void;
  onDeleteConversation: (id: number) => void;
  user: UserProfile;
  onLogout: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onSelectTab,
  conversations,
  activeConversationId,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  user,
  onLogout,
}) => {
  return (
    <aside className="libra-sidebar">
      {/* En-tête avec logo et nom de l'application */}
      <div className="libra-brand-mini">
        <LibraLogo size={36} />
        <div>
          <span className="libra-brand-title">LIBRA</span>
          <span className="libra-brand-sub">Droit Mali &amp; OHADA</span>
        </div>
      </div>

      {/* Bouton principal : Nouveau chat */}
      <button type="button" className="libra-new-chat-btn" onClick={onNewChat}>
        <MessageSquarePlus size={17} /> Nouveau chat
      </button>

      {/* Navigation principale */}
      <div className="libra-nav-section-title">Espaces de travail</div>
      <nav className="libra-nav-list">
        <button
          type="button"
          className={`libra-nav-item ${activeTab === 'cases' ? 'active' : ''}`}
          onClick={() => onSelectTab('cases')}
        >
          <FolderOpen size={17} /> Mes dossiers
        </button>
        <button
          type="button"
          className={`libra-nav-item ${activeTab === 'documents' ? 'active' : ''}`}
          onClick={() => onSelectTab('documents')}
        >
          <FileText size={17} /> Mes documents
        </button>
        <button
          type="button"
          className={`libra-nav-item ${activeTab === 'analyses' ? 'active' : ''}`}
          onClick={() => onSelectTab('analyses')}
        >
          <ShieldCheck size={17} /> Analyses enregistrées
        </button>
        <button
          type="button"
          className={`libra-nav-item ${activeTab === 'library' ? 'active' : ''}`}
          onClick={() => onSelectTab('library')}
        >
          <BookOpen size={17} /> Bibliothèque juridique
        </button>
      </nav>

      {/* Historique des conversations */}
      <div className="libra-nav-section-title" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <History size={13} /> Historique des conversations
      </div>
      <div className="libra-history-list">
        {conversations.length === 0 && (
          <p style={{ fontSize: '0.8rem', color: 'var(--libra-vieux-rose)', padding: '6px 8px' }}>
            Aucune conversation pour le moment.
          </p>
        )}
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`libra-history-item ${
              activeTab === 'chat' && activeConversationId === conv.id ? 'active' : ''
            }`}
            onClick={() => onSelectConversation(conv.id)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter') onSelectConversation(conv.id);
            }}
          >
            <span className="libra-history-title" title={conv.title}>
              {conv.title}
            </span>
            <button
              type="button"
              onClick={(e) => {
                // Empêche le clic de sélectionner la conversation qu'on veut supprimer.
                e.stopPropagation();
                onDeleteConversation(conv.id);
              }}
              title="Supprimer cette conversation"
              style={{
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--libra-vieux-rose)',
              }}
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}
      </div>

      {/* Pied de barre : utilisateur connecté + déconnexion */}
      <div className="libra-user-footer">
        <div className="libra-user-badge">
          <div>
            <strong>{user.full_name}</strong>
            <div style={{ fontSize: '0.72rem', color: 'var(--libra-vieux-rose)' }}>
              {user.role}
            </div>
          </div>
          <button
            type="button"
            onClick={onLogout}
            title="Se déconnecter"
            style={{
              background: 'none',
              border: 'none',
              cursor: 'pointer',
              color: 'var(--libra-prune-fonce)',
            }}
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
};
