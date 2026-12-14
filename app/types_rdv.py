"""
Types de RDV de la charte graphique (liste « Nom RDV » de l'interface).

Les couleurs sont celles de frontend/src/theme/couleursRdv.ts (CATEGORIES_RDV) ;
les durées par défaut sont des valeurs proposées, modifiables dans la base.

completer_types_charte() ajoute les types qui manquent et renomme les anciens
libellés (« Kiné » -> « Rdv Kiné plateau », « RDV extérieur » -> « RdV extérieur »)
sans toucher aux RDV existants (ils gardent le même type). Appelé par scripts/seed.py ;
la migration Alembic e5b1c7a3d820 fait la même chose sur une base existante.

Attention : le solveur reconnaît les types à des mots de leur libellé
(« kiné », « repas », « toilette » : voir app/services/planification.py).
"""

from sqlalchemy.orm import Session

from app import models as m

# (libellé, couleur, durée par défaut en minutes), dans l'ordre de la charte
TYPES_CHARTE = [
    ("Repas", "#3f128a", 30),
    ("Prise de sang", "#b32c2c", 15),
    ("Rdv Kiné chambre", "#a430c1", 30),
    ("Rdv Kiné plateau", "#e2a9f0", 30),
    ("RdV extérieur", "#c1ff72", 120),
    ("Visite", "#ce7600", 60),
    ("Indisponible", "#ff9999", 60),
    ("ETP", "#3b99f0", 60),
    ("Arthromoteur", "#ff5757", 30),
    ("Soins pluripro", "#995a34", 30),
    ("Staff", "#6d7624", 60),
    ("Transmissions", "#ff914d", 30),
]

# Ancien libellé -> libellé de la charte (même type, mêmes RDV)
RENOMMAGES = {"Kiné": "Rdv Kiné plateau", "RDV extérieur": "RdV extérieur"}


def completer_types_charte(session: Session) -> list[str]:
    """Renomme puis ajoute les types de la charte manquants. Renvoie ce qui a changé."""
    changements = []
    types = {t.libelle: t for t in session.query(m.TypeRDV).all()}
    for ancien, nouveau in RENOMMAGES.items():
        if ancien in types and nouveau not in types:
            types[ancien].libelle = nouveau
            types[nouveau] = types.pop(ancien)
            changements.append(f"  type renommé : « {ancien} » -> « {nouveau} »")
    for libelle, couleur, duree in TYPES_CHARTE:
        if libelle not in types:
            session.add(m.TypeRDV(libelle=libelle, couleur=couleur, duree_par_defaut=duree))
            changements.append(f"  type ajouté : « {libelle} »")
    session.flush()
    return changements
