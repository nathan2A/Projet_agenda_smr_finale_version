/**
 * Agenda d'un patient consulté par un soignant (depuis l'Annuaire ou une Unité).
 * Même écran que la vue patient, avec en plus (maquette 28) :
 *  - « Activité » (page en cours de développement) ;
 *  - le bouton « Apte » (vert) / « Inapte » (rouge) : un clic change l'état.
 *    Inapte : le nom du patient passe en rouge partout côté soignants, et
 *    un avertissement à cocher apparaît quand on lui donne un RDV.
 * Ces deux blocs n'existent pas dans l'agenda vu par le patient lui-même.
 */
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { BlocOrange } from "@/components/planning/BlocOrange";
import { VueSemaine } from "@/components/planning/VueSemaine";
import { Chargement, ListeVide } from "@/components/ui/Etats";
import { usePatients } from "@/hooks/useReferentiel";
import { useUtilisateur } from "@/hooks/useAuth";
import { useNotifications } from "@/hooks/useNotifications";
import { useProfils } from "@/hooks/useProfils";
import { estErreurApi } from "@/services/api";
import { formatNom } from "@/utils/noms";

/** Bouton « Apte » (vert) / « Inapte » (rouge) : un clic bascule l'état du patient. */
function BoutonAptitude({ patientId, apte }: { patientId: number; apte: boolean }) {
  const { changerAptitude } = useProfils();
  const { erreur } = useNotifications();
  const [envoi, setEnvoi] = useState(false);
  const basculer = async () => {
    setEnvoi(true);
    try {
      await changerAptitude(patientId, !apte);
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : undefined);
    } finally {
      setEnvoi(false);
    }
  };
  return (
    <button
      type="button"
      onClick={basculer}
      disabled={envoi}
      aria-pressed={!apte}
      title={apte ? "Cliquer pour déclarer le patient inapte" : "Cliquer pour déclarer le patient apte"}
      className={`flex min-h-[3.9rem] w-full items-center justify-center rounded-charte px-[1rem] text-[1.4rem] font-bold text-white transition hover:brightness-95 active:brightness-90 disabled:opacity-60 ${apte ? "bg-succes" : "bg-inapte"}`}
    >
      {apte ? "Apte" : "Inapte"}
    </button>
  );
}

export function PageAgendaPatient() {
  const id = Number(useParams().patientId);
  const moi = useUtilisateur();
  const navigate = useNavigate();
  const { data: patients, isPending } = usePatients();
  if (isPending) return <Chargement />;
  const p = patients?.find((x) => x.id === id);
  if (!p) return <ListeVide texte="Ce patient est introuvable." />;
  const titre = `${formatNom(p)}${p.chambre ? ` : ${p.chambre.numero}` : ""}`;
  return (
    <VueSemaine
      key={id}
      titre={titre}
      lienTitre={`/patients/${id}/profil`}
      patientId={id}
      modifiable
      defautsCreation={{ patientIds: [id], soignantIds: [moi.id] }}
      titreInapte={!p.apte}
      actionsEntete={
        <>
          <BlocOrange onClick={() => navigate("/activite")}>
            <span className="text-[1.3rem]">Activité</span>
          </BlocOrange>
          <BoutonAptitude patientId={id} apte={p.apte} />
        </>
      }
    />
  );
}
