/**
 * Planning des soignants jour par jour (import Excel, vrai backend seulement).
 * GET  /planning-soignants/modele : fichier Excel prêt à remplir ;
 * POST /planning-soignants/import : import du fichier rempli (tout ou rien).
 */
import { appeler } from "./client";

export interface BilanImportPlanning {
  ok: boolean;
  erreurs: string[];
  nbErreurs: number;
  nbSoignants: number;
  nbJoursTravailles: number;
  nbJoursRepos: number;
  du: string | null;
  au: string | null;
}

interface ImportPlanningJSON {
  ok: boolean;
  erreurs: string[];
  nb_erreurs: number;
  nb_soignants: number;
  nb_jours_travailles: number;
  nb_jours_repos: number;
  du: string | null;
  au: string | null;
}

/** Télécharge le modèle (`du` : « AAAA-MM-JJ ») et l'enregistre dans le dossier Téléchargements. */
export async function telechargerModele(du: string, jours = 14): Promise<void> {
  const fichier = await appeler<Blob>({ methode: "GET", chemin: "/planning-soignants/modele", query: { du, jours }, binaire: true });
  const lien = document.createElement("a");
  lien.href = URL.createObjectURL(fichier);
  lien.download = `planning_soignants_${du}.xlsx`;
  lien.click();
  URL.revokeObjectURL(lien.href);
}

export async function importer(fichier: File): Promise<BilanImportPlanning> {
  const r = await appeler<ImportPlanningJSON>({
    methode: "POST",
    chemin: "/planning-soignants/import",
    fichier: { champ: "fichier", contenu: fichier },
  });
  return {
    ok: r.ok,
    erreurs: r.erreurs,
    nbErreurs: r.nb_erreurs,
    nbSoignants: r.nb_soignants,
    nbJoursTravailles: r.nb_jours_travailles,
    nbJoursRepos: r.nb_jours_repos,
    du: r.du,
    au: r.au,
  };
}
