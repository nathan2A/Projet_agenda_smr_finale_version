/** Configuration lue dans les variables d'environnement Vite (.env). */
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";
export const API_URL = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");
export const POLLING_MS = Number(import.meta.env.VITE_POLLING_MS) || 30_000;

/**
 * Planification automatique (bouton « Synchroniser ») ; le vrai backend doit aussi
 * l'autoriser (PLANIFICATION_AUTO_AUTORISEE=true dans son .env) :
 * crée les toilettes et séances de kiné manquantes et laisse le solveur choisir
 * l'aide-soignante et le kiné. Désactivée si absente ou différente de "true".
 */
export const PLANIFICATION_AUTO = import.meta.env.VITE_PLANIFICATION_AUTO === "true";
/** Minutes minimum entre la fin de la toilette et le début du kiné (mode automatique). */
export const DELAI_TOILETTE_KINE_MIN = Math.max(0, Number(import.meta.env.VITE_DELAI_TOILETTE_KINE_MIN) || 0);
