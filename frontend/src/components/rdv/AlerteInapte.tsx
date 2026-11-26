/**
 * Patient « Inapte » (bouton des soignants) : avertissement à cocher avant de
 * lui donner un RDV. Il n'empêche pas de planifier, mais le soignant doit
 * cocher la case pour valider (création, modification, glisser-déposer).
 */
import { useId, useState } from "react";
import { Modal } from "@/components/ui/Modal";

export const MESSAGE_INAPTE = "Le patient est aujourd'hui inapte à la pratique";

/** Case à cocher affichée dans les pop-ups « Nouveau RDV » et « Modifier le RDV ». */
export function CaseInapte({ noms, coche, onChange, erreur }: { noms: string[]; coche: boolean; onChange: (v: boolean) => void; erreur?: boolean }) {
  const id = useId();
  return (
    <div
      role="group"
      aria-label="Patient inapte"
      className={`!mt-[0.8rem] -ml-[0.9rem] rounded-charte border-[0.15rem] bg-fond-inapte px-[0.8rem] py-[0.4rem] ${erreur ? "border-erreur" : "border-inapte"}`}
    >
      <label htmlFor={id} className="flex cursor-pointer items-start gap-[0.6rem] font-medium text-inapte">
        <input id={id} type="checkbox" checked={coche} onChange={(e) => onChange(e.target.checked)} className="mt-[0.45rem] h-[1rem] w-[1rem] shrink-0" />
        <span>
          {MESSAGE_INAPTE}
          <span className="block text-[0.95rem] font-normal">{noms.join(", ")}</span>
        </span>
      </label>
    </div>
  );
}

/** Glisser-déposer d'un RDV d'un patient inapte : même case, dans un petit pop-up. */
export function ConfirmationInapteModal({ noms, onValider, onAnnuler }: { noms: string[]; onValider: () => void; onAnnuler: () => void }) {
  const [coche, setCoche] = useState(false);
  return (
    <Modal titre="Patient inapte" titreAccessible="Patient inapte" onFermer={onAnnuler}>
      <div className="pl-[0.9rem]">
        <CaseInapte noms={noms} coche={coche} onChange={setCoche} />
        <div className="!mt-[1.2rem] -ml-[0.9rem] flex items-baseline justify-between gap-[1rem]">
          <button type="button" data-autofocus disabled={!coche} onClick={onValider} className="text-[1.45rem] text-valider underline disabled:opacity-40">
            Valider le déplacement
          </button>
          <button type="button" onClick={onAnnuler} className="text-[1.2rem] underline">
            Annuler
          </button>
        </div>
      </div>
    </Modal>
  );
}
