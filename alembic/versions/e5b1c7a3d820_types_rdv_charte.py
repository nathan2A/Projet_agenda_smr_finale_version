"""types de RDV de la charte (liste « Nom RDV »)

Ajoute les types de la charte graphique qui manquent (Repas, Prise de sang,
Rdv Kiné chambre, Indisponible, ETP, Soins pluripro, Staff, Transmissions…)
et renomme « Kiné » en « Rdv Kiné plateau » et « RDV extérieur » en
« RdV extérieur » (les RDV existants gardent leur type). Même liste que
app/types_rdv.py, recopiée ici pour que la migration ne dépende pas du code.

Revision ID: e5b1c7a3d820
Revises: c4a8f2d61e07
Create Date: 2026-12-14 09:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e5b1c7a3d820'
down_revision: Union[str, Sequence[str], None] = 'c4a8f2d61e07'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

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
RENOMMAGES = {"Kiné": "Rdv Kiné plateau", "RDV extérieur": "RdV extérieur"}
NOUVEAUX = ["Repas", "Prise de sang", "Rdv Kiné chambre", "Indisponible", "ETP", "Soins pluripro", "Staff", "Transmissions"]


def upgrade() -> None:
    """Upgrade schema."""
    connexion = op.get_bind()
    existants = set(connexion.execute(sa.text("SELECT libelle FROM types_rdv")).scalars())
    for ancien, nouveau in RENOMMAGES.items():
        if ancien in existants and nouveau not in existants:
            connexion.execute(sa.text("UPDATE types_rdv SET libelle = :n WHERE libelle = :a"), {"n": nouveau, "a": ancien})
            existants = (existants - {ancien}) | {nouveau}
    for libelle, couleur, duree in TYPES_CHARTE:
        if libelle not in existants:
            connexion.execute(
                sa.text("INSERT INTO types_rdv (libelle, couleur, duree_par_defaut) VALUES (:l, :c, :d)"),
                {"l": libelle, "c": couleur, "d": duree},
            )


def downgrade() -> None:
    """Downgrade schema : retire les types ajoutés s'ils ne sont pas utilisés, rétablit les anciens libellés."""
    connexion = op.get_bind()
    for libelle in NOUVEAUX:
        connexion.execute(
            sa.text("DELETE FROM types_rdv WHERE libelle = :l AND NOT EXISTS (SELECT 1 FROM rdv WHERE rdv.type_id = types_rdv.id)"),
            {"l": libelle},
        )
    for ancien, nouveau in RENOMMAGES.items():
        connexion.execute(sa.text("UPDATE types_rdv SET libelle = :a WHERE libelle = :n"), {"a": ancien, "n": nouveau})
