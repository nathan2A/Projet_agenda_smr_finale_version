/**
 * Pop-up « Ce RDV a été annulé par … » : affiché à la connexion et à chaque
 * actualisation tant que la personne (patient ou soignant concerné par le RDV)
 * n'a pas cliqué sur « J'ai compris ». La personne qui annule n'est pas prévenue.
 */
import { useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FaCalendarXmark } from "react-icons/fa6";
import { notificationsApi, POLLING_MS } from "@/services/api";
import { couleurRdv } from "@/theme/couleursRdv";
import { depuisIso, jourCourtEtDate, plageHoraire } from "@/utils/dates";
import { BoutonFermer } from "./BoutonFermer";
import { useDialogue } from "./useDialogue";

function Fenetre({ children, onFermer }: { children: ReactNode; onFermer: () => void }) {
  const ref = useDialogue<HTMLDivElement>(onFermer);
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/15">
      <div
        ref={ref}
        role="alertdialog"
        aria-modal="true"
        aria-label="RDV annulé"
        tabIndex={-1}
        className="relative w-[31rem] rounded-charte border border-black bg-white py-[0.9rem] pl-[1rem] pr-[2.6rem] shadow-lg"
      >
        {children}
        <BoutonFermer onClick={onFermer} />
      </div>
    </div>
  );
}

export function PopupAnnulations() {
  const queryClient = useQueryClient();
  const [envoi, setEnvoi] = useState(false);
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: notificationsApi.lister,
    refetchInterval: POLLING_MS,
  });
  if (!data?.length) return null;

  // « J'ai compris » (ou la croix) : les messages affichés ne reviendront plus
  const compris = async () => {
    if (envoi) return;
    setEnvoi(true);
    await Promise.all(data.map((n) => notificationsApi.marquerLue(n.id).catch(() => undefined)));
    await queryClient.invalidateQueries({ queryKey: ["notifications"] });
    setEnvoi(false);
  };

  return (
    <Fenetre onFermer={compris}>
      <div className="flex items-start gap-[0.9rem]">
        <span className="grid h-[2.9rem] w-[2.9rem] shrink-0 place-items-center rounded-full bg-black text-[1.35rem] text-white">
          <FaCalendarXmark aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-[1rem] font-medium">{data.length > 1 ? `${data.length} RDV annulés` : "RDV annulé"}</p>
          <ul className="mt-[0.3rem] max-h-[50vh] space-y-[0.6rem] overflow-y-auto text-[1rem]" role="alert">
            {data.map((n) => (
              <li key={n.id}>
                <p className="font-medium">{n.message}</p>
                {n.rdv && (
                  <p className="flex items-center gap-[0.4rem] text-[0.92rem] text-[#444]">
                    <span
                      aria-hidden
                      className="inline-block h-[0.8rem] w-[0.8rem] shrink-0 rounded-full"
                      style={{ backgroundColor: couleurRdv(n.rdv.type.categorie, n.rdv.type.couleurBackend) }}
                    />
                    {n.rdv.type.libelle}, {jourCourtEtDate(depuisIso(n.rdv.debut))}, {plageHoraire(depuisIso(n.rdv.debut), depuisIso(n.rdv.fin))}
                  </p>
                )}
              </li>
            ))}
          </ul>
          <button type="button" data-autofocus disabled={envoi} onClick={compris} className="mt-[0.7rem] text-[1.1rem] text-lien underline disabled:opacity-50">
            J'ai compris
          </button>
        </div>
      </div>
    </Fenetre>
  );
}
