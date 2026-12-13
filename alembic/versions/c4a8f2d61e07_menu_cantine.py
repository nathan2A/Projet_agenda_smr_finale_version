"""menu de la cantine (PDF déposé par l'administrateur)

Revision ID: c4a8f2d61e07
Revises: b7d3e1f0a952
Create Date: 2026-12-13 15:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c4a8f2d61e07'
down_revision: Union[str, Sequence[str], None] = 'b7d3e1f0a952'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'menus_cantine',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nom_fichier', sa.String(length=255), nullable=False),
        sa.Column('contenu', sa.LargeBinary(), nullable=False),
        sa.Column('taille', sa.Integer(), nullable=False),
        sa.Column('ajoute_le', sa.DateTime(), nullable=False),
        sa.Column('ajoute_par_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['ajoute_par_id'], ['utilisateurs.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('menus_cantine')
