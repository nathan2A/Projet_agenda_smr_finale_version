/**
 * Onglet « Menu » : menu de la cantine (PDF), visible par tous.
 * L'administrateur (rôle backend « administrateur ») peut déposer un nouveau
 * menu, qui remplace l'ancien, ou le retirer.
 * Le PDF est chargé avec le jeton de connexion puis affiché dans le lecteur
 * PDF du navigateur (adresse « blob: » locale).
 */
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { format } from "date-fns";
import { FaUtensils } from "react-icons/fa6";
import { EnteteDate } from "@/components/layout/EnteteDate";
import { BandeauHorsLigne, Chargement } from "@/components/ui/Etats";
import { Modal } from "@/components/ui/Modal";
import { useAuth } from "@/hooks/useAuth";
import { useNotifications } from "@/hooks/useNotifications";
import { estErreurApi, menuApi } from "@/services/api";
import { depuisIso } from "@/utils/dates";

const TAILLE_MAX = 10 * 1024 * 1024; // comme le backend (app/routers/menu.py)

export function PageMenu() {
  const { utilisateur } = useAuth();
  const estAdmin = utilisateur?.roleBackend === "administrateur";
  const { succes, erreur } = useNotifications();
  const queryClient = useQueryClient();
  const champFichier = useRef<HTMLInputElement>(null);
  const [enCours, setEnCours] = useState(false);
  const [confirmerRetrait, setConfirmerRetrait] = useState(false);

  const infos = useQuery({ queryKey: ["menu"], queryFn: menuApi.lire, refetchInterval: false });
  // Le PDF n'est rechargé que si un autre menu a été déposé (date de dépôt dans la clé)
  const pdf = useQuery({
    queryKey: ["menu", "fichier", infos.data?.ajouteLe],
    queryFn: menuApi.fichier,
    enabled: !!infos.data,
    refetchInterval: false,
    staleTime: Infinity,
  });
  const [adresse, setAdresse] = useState<string | null>(null);
  useEffect(() => {
    if (!pdf.data || !infos.data) return setAdresse(null);
    const url = URL.createObjectURL(new Blob([pdf.data], { type: "application/pdf" }));
    setAdresse(url);
    return () => URL.revokeObjectURL(url);
  }, [pdf.data, infos.data]);

  const deposer = async (fichier: File | undefined) => {
    if (champFichier.current) champFichier.current.value = ""; // pour pouvoir redéposer le même fichier
    if (!fichier) return;
    if (fichier.type !== "application/pdf" && !fichier.name.toLowerCase().endsWith(".pdf")) {
      return erreur("Le menu doit être un fichier PDF.");
    }
    if (fichier.size > TAILLE_MAX) return erreur("Fichier trop volumineux (10 Mo maximum).");
    setEnCours(true);
    try {
      await menuApi.deposer(fichier);
      await queryClient.invalidateQueries({ queryKey: ["menu"] });
      succes("Le nouveau menu est en ligne : tout le monde peut le consulter.");
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : "Le menu n'a pas pu être déposé.");
    } finally {
      setEnCours(false);
    }
  };

  const retirer = async () => {
    setConfirmerRetrait(false);
    setEnCours(true);
    try {
      await menuApi.retirer();
      await queryClient.invalidateQueries({ queryKey: ["menu"] });
      succes("Le menu a été retiré.");
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : "Le menu n'a pas pu être retiré.");
    } finally {
      setEnCours(false);
    }
  };

  const bouton = "rounded-charte px-[1.4rem] py-[0.55rem] text-[1.05rem] font-semibold transition hover:brightness-95 disabled:cursor-wait disabled:opacity-60";
  const menu = infos.data;

  return (
    <div className="px-[2.2rem] pb-[2rem]">
      <EnteteDate />
      <h1 className="mt-[0.4rem] text-center text-[2.9rem] font-normal">MENU</h1>

      {estAdmin && (
        <div className="mx-auto mt-[0.6rem] flex max-w-[60rem] flex-wrap items-center justify-center gap-[0.8rem]">
          <button type="button" className={`${bouton} bg-jour`} disabled={enCours} onClick={() => champFichier.current?.click()}>
            {enCours ? "Envoi en cours…" : menu ? "Remplacer le menu (PDF)" : "Déposer le menu (PDF)"}
          </button>
          {menu && (
            <button type="button" className={`${bouton} bg-gris`} disabled={enCours} onClick={() => setConfirmerRetrait(true)}>
              Retirer le menu
            </button>
          )}
          <input
            ref={champFichier}
            type="file"
            accept="application/pdf,.pdf"
            className="hidden"
            aria-label="Fichier PDF du menu de la cantine"
            onChange={(e) => deposer(e.target.files?.[0])}
          />
        </div>
      )}

      <div className="mx-auto mt-[1rem] max-w-[60rem]">
        {infos.isPending ? (
          <Chargement texte="Chargement du menu…" />
        ) : infos.isError ? (
          <BandeauHorsLigne message="Impossible de charger le menu." onReessayer={() => infos.refetch()} />
        ) : !menu ? (
          <div className="mx-auto mt-[2rem] flex max-w-[36rem] flex-col items-center gap-[1rem] rounded-charte bg-gris px-[2rem] py-[2.4rem] text-center">
            <FaUtensils aria-hidden className="text-[2.6rem] text-[#555]" />
            <p className="text-[1.4rem]">Aucun menu n'est disponible pour le moment.</p>
            {estAdmin && <p className="text-[1.05rem] text-[#555]">Déposez le menu de la cantine au format PDF.</p>}
          </div>
        ) : (
          <>
            <p className="text-center text-[1rem] text-[#555]">
              Menu mis en ligne le {format(depuisIso(menu.ajouteLe), "dd/MM/yyyy 'à' HH'h'mm")}
              {menu.ajoutePar ? ` par ${menu.ajoutePar}` : ""}
              {adresse && (
                <>
                  {" · "}
                  <a href={adresse} target="_blank" rel="noreferrer" className="underline">
                    Ouvrir en plein écran
                  </a>
                </>
              )}
            </p>
            {pdf.isError ? (
              <div className="mt-[0.8rem]">
                <BandeauHorsLigne message="Impossible d'afficher le menu." onReessayer={() => pdf.refetch()} />
              </div>
            ) : adresse ? (
              <iframe
                src={adresse}
                title="Menu de la cantine"
                className="mt-[0.8rem] h-[75vh] w-full rounded-charte border border-black bg-white"
              />
            ) : (
              <Chargement texte="Chargement du PDF…" />
            )}
          </>
        )}
      </div>

      {confirmerRetrait && (
        <Modal titre="Retirer le menu" titreAccessible="Retirer le menu" onFermer={() => setConfirmerRetrait(false)}>
          <p className="text-center">Le menu ne sera plus visible par personne. Continuer ?</p>
          <div className="mt-[1rem] flex justify-center gap-[0.8rem]">
            <button type="button" className={`${bouton} bg-gris`} onClick={() => setConfirmerRetrait(false)} data-autofocus>
              Annuler
            </button>
            <button type="button" className={`${bouton} bg-jour`} onClick={retirer}>
              Retirer
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
