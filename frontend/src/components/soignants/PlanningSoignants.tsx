/**
 * Bloc « Planning des soignants » de l'Annuaire : télécharger le modèle Excel
 * (soignants x jours, pré-rempli), puis importer le fichier rempli. Le solveur
 * (« Synchroniser ») et les conflits utilisent ensuite ces horaires jour par
 * jour (repos compris). Format : voir app/services/planning_soignants.py.
 */
import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { format } from "date-fns";
import { useNotifications } from "@/hooks/useNotifications";
import { estErreurApi, planningSoignantsApi } from "@/services/api";
import { depuisIso, jjmmaaaa } from "@/utils/dates";

const JOURS_MODELE = 14;

export function PlanningSoignants() {
  const { succes, erreur } = useNotifications();
  const queryClient = useQueryClient();
  const champFichier = useRef<HTMLInputElement>(null);
  const [enCours, setEnCours] = useState<"modele" | "import" | null>(null);

  const telecharger = async () => {
    setEnCours("modele");
    try {
      await planningSoignantsApi.telechargerModele(format(new Date(), "yyyy-MM-dd"), JOURS_MODELE);
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : "Le modèle n'a pas pu être téléchargé.");
    } finally {
      setEnCours(null);
    }
  };

  const importer = async (fichier: File | undefined) => {
    if (!fichier) return;
    setEnCours("import");
    try {
      const b = await planningSoignantsApi.importer(fichier);
      if (b.ok && b.du && b.au) {
        await queryClient.invalidateQueries();
        succes(
          `Planning importé du ${jjmmaaaa(depuisIso(b.du))} au ${jjmmaaaa(depuisIso(b.au))} : `
            + `${b.nbSoignants} soignant(s), ${b.nbJoursTravailles} jour(s) travaillé(s), ${b.nbJoursRepos} repos.`,
        );
      } else {
        const reste = b.nbErreurs - b.erreurs.length;
        erreur(
          "Rien n'a été importé : corrigez le fichier puis réessayez.",
          reste > 0 ? [...b.erreurs, `… et ${reste} autre(s) erreur(s).`] : b.erreurs,
          "Import du planning",
        );
      }
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : "Le fichier n'a pas pu être importé.");
    } finally {
      setEnCours(null);
      if (champFichier.current) champFichier.current.value = ""; // pour pouvoir réimporter le même fichier
    }
  };

  const bouton = "rounded-charte bg-jour px-[1.2rem] py-[0.5rem] text-[1rem] font-semibold transition hover:brightness-95 disabled:cursor-wait disabled:opacity-60";
  return (
    <section className="mt-[1.6rem] rounded-charte border border-black px-[1rem] py-[0.8rem]" aria-labelledby="planning-soignants">
      <h2 id="planning-soignants" className="text-[1.2rem] font-semibold">Planning des soignants (jours et horaires)</h2>
      <p className="mt-[0.2rem] text-[0.95rem] text-[#444]">
        Téléchargez le modèle Excel ({JOURS_MODELE} jours à partir d'aujourd'hui), indiquez pour chaque jour une plage
        (6:30-14:30), un code d'équipe (M, AM, J) ou « repos », puis importez-le. « Synchroniser » utilisera ces horaires.
      </p>
      <div className="mt-[0.6rem] flex gap-[0.8rem]">
        <button type="button" className={bouton} onClick={telecharger} disabled={enCours !== null}>
          {enCours === "modele" ? "Téléchargement…" : "Télécharger le modèle Excel"}
        </button>
        <button type="button" className={bouton} onClick={() => champFichier.current?.click()} disabled={enCours !== null}>
          {enCours === "import" ? "Import en cours…" : "Importer le planning (.xlsx)"}
        </button>
        <input
          ref={champFichier}
          type="file"
          accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          className="hidden"
          aria-label="Fichier Excel du planning des soignants"
          onChange={(e) => importer(e.target.files?.[0])}
        />
      </div>
    </section>
  );
}
