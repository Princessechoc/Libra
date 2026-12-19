// ============================================================================
// ÉCRAN DE CONNEXION ET D'INSCRIPTION SÉCURISÉE
// ----------------------------------------------------------------------------
// Garantit la confidentialité et le cloisonnement des dossiers : chaque avocat,
// magistrat ou juriste s'authentifie avant d'accéder à ses données.
// ============================================================================

import React, { useState } from 'react';
import { loginUser, registerUser } from '../services/api';
import type { AuthResponse } from '../types/libra';
import { LibraLogo } from './LibraLogo';

interface AuthScreenProps {
  onAuthenticated: (auth: AuthResponse) => void;
}

export const AuthScreen: React.FC<AuthScreenProps> = ({ onAuthenticated }) => {
  // useState : Hook React qui mémorise une valeur et ré-affiche le composant quand elle change.
  const [isRegisterMode, setIsRegisterMode] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [role, setRole] = useState('Avocat');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  /** Gère la soumission du formulaire (connexion ou création de compte). */
  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const response = isRegisterMode
        ? await registerUser(email, password, fullName, role)
        : await loginUser(email, password);
      onAuthenticated(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erreur de connexion.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="libra-auth-overlay">
      <form className="libra-auth-card" onSubmit={handleSubmit}>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
          <LibraLogo size={56} />
          <h2 style={{ letterSpacing: '0.06em' }}>LIBRA</h2>
          <p style={{ fontSize: '0.84rem', color: 'var(--libra-vieux-rose)', textAlign: 'center' }}>
            Assistant juridique intelligent &amp; pédagogique — Mali &amp; OHADA
          </p>
        </div>

        {error && (
          <div
            style={{
              backgroundColor: 'var(--libra-risque-eleve-bg)',
              color: 'var(--libra-risque-eleve-txt)',
              padding: '9px 12px',
              borderRadius: 10,
              fontSize: '0.84rem',
            }}
          >
            {error}
          </div>
        )}

        {isRegisterMode && (
          <>
            <input
              className="libra-input"
              type="text"
              placeholder="Nom complet (ex. Me Aminata Traoré)"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
            <select
              className="libra-select"
              value={role}
              onChange={(e) => setRole(e.target.value)}
            >
              <option value="Avocat">Avocat / Avocate</option>
              <option value="Magistrat">Juge / Magistrat</option>
              <option value="Juriste">Juriste d'entreprise</option>
              <option value="Assistant juridique">Assistant juridique</option>
            </select>
          </>
        )}

        <input
          className="libra-input"
          type="email"
          placeholder="Adresse e-mail professionnelle"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />

        <input
          className="libra-input"
          type="password"
          placeholder="Mot de passe (min. 6 caractères)"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={6}
          required
        />

        <button type="submit" className="libra-send-btn" style={{ justifyContent: 'center', padding: 11 }} disabled={loading}>
          {loading
            ? 'Vérification en cours...'
            : isRegisterMode
              ? 'Créer mon espace sécurisé'
              : 'Se connecter à LIBRA'}
        </button>

        <button
          type="button"
          onClick={() => {
            setIsRegisterMode(!isRegisterMode);
            setError(null);
          }}
          style={{
            background: 'none',
            border: 'none',
            color: 'var(--libra-vieux-rose)',
            cursor: 'pointer',
            fontSize: '0.84rem',
            textDecoration: 'underline',
          }}
        >
          {isRegisterMode
            ? 'Déjà inscrit(e) ? Se connecter'
            : "Nouveau profil ? Créer un compte sécurisé"}
        </button>
      </form>
    </div>
  );
};
