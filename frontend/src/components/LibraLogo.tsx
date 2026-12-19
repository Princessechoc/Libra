// ============================================================================
// COMPOSANT LOGO LIBRA (BALANCE DE JUSTICE SVG)
// ----------------------------------------------------------------------------
// Un composant React est une fonction qui retourne du JSX (ressemblant à du HTML).
// Ici, nous dessinons un logo vectoriel (SVG) net à toute taille, utilisant
// les couleurs officielles de LIBRA (#49313D, #B9788A, #E8D6B5).
// ============================================================================

import React from 'react';

interface LibraLogoProps {
  // Taille du logo en pixels (optionnelle, 42 par défaut).
  size?: number;
}

export const LibraLogo: React.FC<LibraLogoProps> = ({ size = 42 }) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Logo LIBRA"
    >
      {/* Fond circulaire doux rose très pâle bordé de champagne */}
      <circle cx="32" cy="32" r="30" fill="#F9EDF0" stroke="#E8D6B5" strokeWidth="2.5" />
      {/* Pilier central de la balance */}
      <path d="M32 14V48" stroke="#49313D" strokeWidth="2.8" strokeLinecap="round" />
      {/* Socle de la balance */}
      <path d="M22 48H42" stroke="#49313D" strokeWidth="3" strokeLinecap="round" />
      {/* Fléau horizontal */}
      <path d="M16 22H48" stroke="#B9788A" strokeWidth="2.6" strokeLinecap="round" />
      {/* Plateau gauche */}
      <path d="M16 22L11 33H21L16 22Z" stroke="#49313D" strokeWidth="1.8" fill="#E8BFC8" />
      {/* Plateau droit */}
      <path d="M48 22L43 33H53L48 22Z" stroke="#49313D" strokeWidth="1.8" fill="#E8BFC8" />
      {/* Sommet doré champagne */}
      <circle cx="32" cy="13" r="3" fill="#E8D6B5" stroke="#49313D" strokeWidth="1.5" />
    </svg>
  );
};
