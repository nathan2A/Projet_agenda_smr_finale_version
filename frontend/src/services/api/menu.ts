/**
 * Menu de la cantine (onglet « Menu ») : un PDF déposé par l'administrateur,
 * visible par tous. GET /menu (infos), GET /menu/fichier (PDF),
 * PUT /menu (dépôt, administrateur), DELETE /menu (retrait, administrateur).
 */
import { appeler } from "./client";

export interface InfosMenu {
  nomFichier: string;
  taille: number; // octets
  ajouteLe: string; // ISO, heure locale
  ajoutePar: string | null;
}

interface MenuJSON {
  nom_fichier: string;
  taille: number;
  ajoute_le: string;
  ajoute_par: string | null;
}

const versInfos = (m: MenuJSON): InfosMenu => ({
  nomFichier: m.nom_fichier,
  taille: m.taille,
  ajouteLe: m.ajoute_le,
  ajoutePar: m.ajoute_par,
});

/** Menu en cours, ou null s'il n'y en a pas. */
export async function lire(): Promise<InfosMenu | null> {
  const m = await appeler<MenuJSON | null>({ methode: "GET", chemin: "/menu" });
  return m ? versInfos(m) : null;
}

export const fichier = (): Promise<Blob> => appeler<Blob>({ methode: "GET", chemin: "/menu/fichier", binaire: true });

export async function deposer(pdf: File): Promise<InfosMenu> {
  return versInfos(await appeler<MenuJSON>({ methode: "PUT", chemin: "/menu", fichier: { champ: "fichier", contenu: pdf } }));
}

export const retirer = (): Promise<void> => appeler<void>({ methode: "DELETE", chemin: "/menu" });
