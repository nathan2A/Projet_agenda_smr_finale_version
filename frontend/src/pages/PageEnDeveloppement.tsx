/**
 * Écran des onglets pas encore développés (« Activité », « Menu »,
 * « Signaler un bug ») : titre de l'onglet et message « En cours de développement ».
 */
import { FaScrewdriverWrench } from "react-icons/fa6";
import { EnteteDate } from "@/components/layout/EnteteDate";

export function PageEnDeveloppement({ titre }: { titre: string }) {
  return (
    <div className="px-[2.2rem] pb-[2rem]">
      <EnteteDate />
      <h1 className="mt-[0.4rem] text-center text-[2.9rem] font-normal uppercase">{titre}</h1>
      <div className="mx-auto mt-[3rem] flex max-w-[36rem] flex-col items-center gap-[1rem] rounded-charte bg-gris px-[2rem] py-[2.4rem] text-center">
        <FaScrewdriverWrench aria-hidden className="text-[2.6rem] text-[#555]" />
        <p className="text-[1.6rem]">Non développé</p>
        <p className="text-[1.15rem] text-[#555]">Cette page est en cours de développement.</p>
      </div>
    </div>
  );
}
