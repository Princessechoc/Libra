// ============================================================================
// POINT D'ENTRÉE REACT (main.tsx)
// ----------------------------------------------------------------------------
// Ce fichier relie le fichier HTML (index.html) à notre composant principal App.
// ============================================================================

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './styles/theme.css';

// Recherche l'élément <div id="root"> dans index.html et y affiche l'application LIBRA.
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
