"""planning des soignants jour par jour (horaires_soignants)

Une ligne par soignant et par date : horaires de travail (debut, fin), ou
repos si debut et fin sont vides. Rempli par l'import Excel
(app/services/planning_soignants.py).

Revision ID: b7d3e1f0a952
Revises: 8e4a2c6d9f15
Create Date: 2026-12-13 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7d3e1f0a952'
down_revision: Union[str, Sequence[str], None] = '8e4a2c6d9f15'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'horaires_soignants',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('soignant_id', sa.Integer(), nullable=False),
        sa.Column('jour', sa.Date(), nullable=False),
        sa.Column('debut', sa.Time(), nullable=True),
        sa.Column('fin', sa.Time(), nullable=True),
        sa.CheckConstraint(
            '(debut IS NULL AND fin IS NULL) OR (debut IS NOT NULL AND fin IS NOT NULL AND fin > debut)',
            name='ck_horaires_soignants_plage',
        ),
        sa.ForeignKeyConstraint(['soignant_id'], ['soignants.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('soignant_id', 'jour', name='uq_horaires_soignants_soignant_jour'),
    )
    op.create_index(op.f('ix_horaires_soignants_jour'), 'horaires_soignants', ['jour'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_horaires_soignants_jour'), table_name='horaires_soignants')
    op.drop_table('horaires_soignants')
