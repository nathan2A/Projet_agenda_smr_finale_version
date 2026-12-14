"""
Ajoute ce dont la planification automatique a besoin (données de développement).

    python scripts/preparer_planification_auto.py               # applique
    python scripts/preparer_planification_auto.py --simulation  # affiche seulement, n'enregistre rien

Sans risque à relancer : rien n'est ajouté en double, rien d'existant n'est modifié.
- un type de RDV « Toilette » (30 min), s'il n'y en a pas ;
- 5 aides-soignantes (as1 à as5, mot de passe test1234), s'il n'y en a aucune :
  3 dans l'équipe du matin, 2 dans celle de l'après-midi ;
- une équipe (matin / après-midi, en alternance) pour chaque soignant qui n'en a
  pas, sauf les kinés (leurs horaires viennent de leur profession).

scripts/seed.py l'appelle automatiquement après avoir rempli la base.
"""

import sys
from pathlib import Path

# Les scripts sont dans scripts/ : on ajoute la racine du dépôt au chemin pour « import app ».
RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from sqlalchemy.orm import Session

from app import models as m
from app.database import SessionLocal
from app.security import hacher_mot_de_passe
from app.services.planification import est_aide_soignant, est_kine, est_type_toilette

MOT_DE_PASSE_TEST = "test1234"
EQUIPES_AIDES_SOIGNANTES = ["matin", "matin", "matin", "apres_midi", "apres_midi"]
EQUIPES = ["matin", "apres_midi"]


def preparer(session: Session, mdp_hash: str | None = None) -> list[str]:
    """Ajoute ce qui manque (sans valider) et renvoie la liste des changements."""
    changements = []
    if not any(est_type_toilette(t.libelle) for t in session.query(m.TypeRDV).all()):
        session.add(m.TypeRDV(libelle="Toilette", couleur="#06B6D4", duree_par_defaut=30))
        changements.append("Type de RDV « Toilette » (30 min) ajouté.")

    soignants = session.query(m.Soignant).filter(m.Soignant.actif.is_(True)).order_by(m.Soignant.id).all()
    if not any(est_aide_soignant(s) for s in soignants):
        mdp_hash = mdp_hash or hacher_mot_de_passe(MOT_DE_PASSE_TEST)
        logins_pris = {login for (login,) in session.query(m.Utilisateur.login).all()}
        for i, equipe in enumerate(EQUIPES_AIDES_SOIGNANTES, start=1):
            login = f"as{i}"
            if login in logins_pris:
                login = f"aide_soignante{i}"
            session.add(m.Soignant(
                login=login, nom=f"AS{i}", prenom="Test", mot_de_passe_hash=mdp_hash,
                profession="Aide-soignante", equipe=equipe,
            ))
            changements.append(f"Aide-soignante {login} ajoutée (équipe {equipe}).")

    sans_equipe = [s for s in soignants if not est_kine(s) and not s.equipe]
    for i, s in enumerate(sans_equipe):
        s.equipe = EQUIPES[i % 2]
        changements.append(f"Équipe « {s.equipe} » donnée à {s.login} ({s.profession}).")
    session.flush()
    return changements


def main(simulation: bool):
    db = SessionLocal()
    try:
        changements = preparer(db)
        print("\n".join(changements) or "Rien à ajouter : la base est déjà prête.")
        if simulation:
            db.rollback()
            print("Simulation : rien n'a été enregistré.")
        else:
            db.commit()
    except Exception:
        db.rollback()
        print("Erreur : rien n'a été enregistré.")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main(simulation="--simulation" in sys.argv)
