// Importation de la fonction defineConfig depuis Vite pour configurer le serveur de développement.
import { defineConfig } from 'vite';
// Importation du plugin React officiel pour compiler le JSX et activer le rechargement rapide (HMR).
import react from '@vitejs/plugin-react';

// Exportation de la configuration Vite :
// - proxy : redirige automatiquement tout appel commençant par "/api" vers le serveur Python FastAPI (port 8000).
// Cela évite les blocages CORS pendant le développement local.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
