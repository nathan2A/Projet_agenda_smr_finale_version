"""
Importe le planning des soignants (jour par jour) depuis un fichier Excel.

    python scripts/importer_planning.py chemin/planning.xlsx
    python scripts/importer_planning.py --modele planning.xlsx [AAAA-MM-JJ] [nb_jours]

--modele : crée un fichier prêt à remplir (soignants actifs x jours, à partir
d'aujourd'hui ou de la date donnée, 14 jours par défaut), pré-rempli avec les
horaires connus.

Format et codes acceptés (M, AM, J, 6:30-14:30, repos…) : voir
app/services/planning_soignants.py ou l'onglet « Aide » du modèle. L'import est
tout ou rien : à la moindre erreur, rien n'est enregistré.
"""

import sys
from pathlib import Path

# Les scripts sont dans scripts/ : on ajoute la racine du dépôt au chemin pour « import app ».
RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from datetime import date

from app.database import SessionLocal
from app.services.planning_soignants import generer_modele, importer_planning


def main(arguments: list[str]):
    if not arguments:
        sys.exit(__doc__)
    db = SessionLocal()
    try:
        if arguments[0] == "--modele":
            if len(arguments) < 2:
                sys.exit("Indiquer le fichier à créer, ex. python scripts/importer_planning.py --modele planning.xlsx")
            du = date.fromisoformat(arguments[2]) if len(arguments) > 2 else date.today()
            jours = int(arguments[3]) if len(arguments) > 3 else 14
            with open(arguments[1], "wb") as sortie:
                sortie.write(generer_modele(db, du, jours))
            print(f"Modèle créé : {arguments[1]} ({jours} jours à partir du {du:%d/%m/%Y}).")
            return
        with open(arguments[0], "rb") as fichier:
            bilan = importer_planning(db, fichier.read())
        if not bilan.ok:
            db.rollback()
            print(f"Rien n'a été importé ({len(bilan.erreurs)} erreur(s)) :")
            for erreur in bilan.erreurs:
                print(f"  - {erreur}")
            sys.exit(1)
        print(
            f"Planning importé du {bilan.du:%d/%m/%Y} au {bilan.au:%d/%m/%Y} : {bilan.nb_soignants} soignant(s), "
            f"{bilan.nb_jours_travailles} jour(s) travaillé(s), {bilan.nb_jours_repos} jour(s) de repos."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
