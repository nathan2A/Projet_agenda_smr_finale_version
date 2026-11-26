/**
 * Fiche d'un patient, vue par un soignant (en cliquant sur le nom du patient
 * en haut de son agenda). Identité, identification, séjour, description de la
 * pathologie / état du patient (modifiable ici directement) ; modifier ou
 * supprimer le profil. Patient « Inapte » : nom et prénom en rouge.
 * Cette fiche n'existe que côté soignants : le patient ne voit jamais la description.
 */
import { useId, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { EnteteDate } from "@/components/layout/EnteteDate";
import { ActionsProfil } from "@/components/profils/ActionsProfil";
import { BandeauHorsLigne, Chargement, ListeVide } from "@/components/ui/Etats";
import { useNotifications } from "@/hooks/useNotifications";
import { useProfils } from "@/hooks/useProfils";
import { usePatients } from "@/hooks/useReferentiel";
import { estErreurApi } from "@/services/api";
import { depuisIso, jjmmaaaa } from "@/utils/dates";
import { formatNom, formatPrenom, identifiantAffiche } from "@/utils/noms";
import { Section } from "./PageProfil";

const date = (iso?: string | null) => (iso ? jjmmaaaa(depuisIso(iso)) : undefined);

/** « Description de la pathologie / état du patient » : affichage, et modification sur place. */
function DescriptionEtat({ patientId, texte }: { patientId: number; texte?: string }) {
  const { modifierDescriptionEtat } = useProfils();
  const { erreur, succes } = useNotifications();
  const idChamp = useId();
  const [saisie, setSaisie] = useState<string | null>(null); // null : lecture
  const [envoi, setEnvoi] = useState(false);

  const enregistrer = async () => {
    if (saisie === null) return;
    setEnvoi(true);
    try {
      await modifierDescriptionEtat(patientId, saisie);
      setSaisie(null);
      succes("La description a été enregistrée.");
    } catch (e) {
      erreur(estErreurApi(e) ? e.message : undefined);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <section className="mt-[1.6rem]" aria-labelledby={`${idChamp}-titre`}>
      <h2 id={`${idChamp}-titre`} className="font-normal underline underline-offset-[0.2rem]">
        Description de la pathologie / état du patient :
      </h2>
      {saisie === null ? (
        <>
          <p className={`whitespace-pre-wrap ${texte ? "" : "text-[#777]"}`}>{texte || "Non renseigné"}</p>
          <button type="button" onClick={() => setSaisie(texte ?? "")} className="text-[1.2rem] text-lien underline">
            Modifier la description
          </button>
        </>
      ) : (
        <>
          <label htmlFor={idChamp} className="sr-only">
            Description de la pathologie / état du patient
          </label>
          <textarea
            id={idChamp}
            autoFocus
            rows={5}
            value={saisie}
            onChange={(e) => setSaisie(e.target.value)}
            className="mt-[0.3rem] block w-full rounded-[0.4rem] border border-[#999] bg-white px-[0.6rem] py-[0.3rem] text-[1.2rem] leading-[1.7rem]"
          />
          <div className="mt-[0.4rem] flex items-baseline gap-[1.4rem] text-[1.2rem]">
            <button type="button" disabled={envoi} onClick={enregistrer} className="text-valider underline disabled:opacity-50">
              {envoi ? "Enregistrement…" : "Enregistrer"}
            </button>
            <button type="button" disabled={envoi} onClick={() => setSaisie(null)} className="underline">
              Annuler
            </button>
          </div>
        </>
      )}
    </section>
  );
}

export function PageFichePatient() {
  const id = Number(useParams().patientId);
  const { data: patients, isPending, isError, refetch } = usePatients();
  if (isPending) return <Chargement />;
  if (isError && !patients) return <BandeauHorsLigne message="Impossible de charger la fiche du patient." onReessayer={() => refetch()} />;
  const p = patients?.find((x) => x.id === id);
  if (!p) return <ListeVide texte="Ce patient est introuvable." />;

  return (
    <div className="px-[2.2rem] pb-[2rem]">
      <EnteteDate />
      <h1 className="mt-[0.4rem] text-center text-[2.9rem] font-normal">FICHE PATIENT</h1>
      <div className="mx-auto mt-[1.4rem] w-full max-w-[44rem] text-[1.55rem] leading-[2.15rem]">
        <Section
          titre="Identité"
          lignes={[
            ["Nom", p.apte ? p.nom.toUpperCase() : <span className="text-inapte">{p.nom.toUpperCase()}</span>],
            ["Prénom", p.apte ? formatPrenom(p.prenom) : <span className="text-inapte">{formatPrenom(p.prenom)}</span>],
            ["Date de naissance", date(p.dateNaissance)],
            ["Email", p.email],
            ["Téléphone", p.telephone],
          ]}
        />
        <Section titre="Identification" lignes={[["Identifiant", identifiantAffiche(p)]]} />
        <Section
          titre="Séjour"
          lignes={[
            ["Chambre", p.chambre ? String(p.chambre.numero) : undefined],
            ["Date d’entrée", date(p.dateArrivee)],
            ["Date de sortie prévue", date(p.dateDepartPrevue)],
          ]}
        />
        <DescriptionEtat key={p.id} patientId={p.id} texte={p.descriptionEtat} />
        <ActionsProfil cible={{ id: p.id, type: "patient", nom: p.nom, prenom: p.prenom }} lienModifier={`/patients/${p.id}/profil/modifier`} />
        <p className="mt-[2rem]">
          <Link to={`/patients/${p.id}/agenda`} className="text-lien underline">
            Retour à l’agenda de {formatNom(p)}
          </Link>
        </p>
      </div>
    </div>
  );
}
