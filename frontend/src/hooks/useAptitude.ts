/**
 * Patients « Inapte » (bouton « Apte / Inapte » des soignants).
 * Côté soignant uniquement : un patient ne voit jamais cette information
 * (la liste /patients est réservée aux soignants).
 */
import { useMemo } from "react";
import { formatNom } from "@/utils/noms";
import { useUtilisateur } from "./useAuth";
import { usePatients } from "./useReferentiel";

export function useInaptes() {
  const moi = useUtilisateur();
  const patients = usePatients(moi.role === "soignant");
  return useMemo(() => {
    const inaptes = (patients.data ?? []).filter((p) => !p.apte);
    const ids = new Set(inaptes.map((p) => p.id));
    const noms = new Set(inaptes.map((p) => formatNom(p)));
    return {
      estInapte: (id: number | null | undefined) => id != null && ids.has(id),
      /** Même test à partir du nom affiché (« DUPONT Daniel »), pour les listes de noms. */
      nomInapte: (nom: string) => noms.has(nom),
    };
  }, [patients.data]);
}
