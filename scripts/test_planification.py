"""
Calcule le planning du 20/10/2026 et l'affiche, SANS rien enregistrer.

    python scripts/test_planification.py

Sert à vérifier rapidement que le solveur fonctionne sur les données de
scripts/seed.py. Pour enregistrer, utiliser scripts/exemple_planification.py.
"""

import sys
from pathlib import Path

# Les scripts sont dans scripts/ : on ajoute la racine du dépôt au chemin pour « import app ».
RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from datetime import date

from app.database import SessionLocal
from app.services.planification import planifier_journee


def main():
    db = SessionLocal()

    try:
        # Exemple : planifier la journée du 20 octobre 2026.
        resultat = planifier_journee(db, date(2026, 10, 20))

        print("Statut :", resultat["statut"])

        if "message" in resultat:
            print(resultat["message"])

        print("\nRendez-vous :")
        for rdv in resultat.get("rdvs", []):
            print(
                f"Patient {rdv['patient_id']} | "
                f"{rdv['type']} | "
                f"{rdv['debut']} -> {rdv['fin']}"
            )

        print("\nRepas :")
        for repas in resultat.get("repas", []):
            print(
                f"Patient {repas['patient_id']} | "
                f"{repas['type']} | "
                f"{repas['debut']} -> {repas['fin']}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()
