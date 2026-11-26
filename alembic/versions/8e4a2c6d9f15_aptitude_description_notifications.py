"""aptitude et description du patient, annulation tracée, notifications

- patients : apte (vrai par défaut) et description_etat (texte facultatif),
  réservés aux soignants.
- rdv : annule_par_id (personne qui a annulé le RDV).
- notifications : messages affichés en pop-up à leur destinataire
  (ex. « Ce RDV a été annulé par QUINET Marc »).

Revision ID: 8e4a2c6d9f15
Revises: 5b2e8f4c1a37
Create Date: 2026-11-26 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8e4a2c6d9f15'
down_revision: Union[str, Sequence[str], None] = '5b2e8f4c1a37'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'patients',
        sa.Column('apte', sa.Boolean(), nullable=False, server_default=sa.text('true')),
    )
    op.add_column('patients', sa.Column('description_etat', sa.Text(), nullable=True))

    op.add_column('rdv', sa.Column('annule_par_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_rdv_annule_par_id_utilisateurs', 'rdv', 'utilisateurs', ['annule_par_id'], ['id']
    )

    op.create_table(
        'notifications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('destinataire_id', sa.Integer(), sa.ForeignKey('utilisateurs.id'), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('rdv_id', sa.Integer(), sa.ForeignKey('rdv.id', ondelete='CASCADE'), nullable=True),
        sa.Column('creee_le', sa.DateTime(), nullable=False),
        sa.Column('lue', sa.Boolean(), nullable=False, server_default=sa.text('false')),
    )
    op.create_index('ix_notifications_destinataire_id', 'notifications', ['destinataire_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_notifications_destinataire_id', table_name='notifications')
    op.drop_table('notifications')
    op.drop_constraint('fk_rdv_annule_par_id_utilisateurs', 'rdv', type_='foreignkey')
    op.drop_column('rdv', 'annule_par_id')
    op.drop_column('patients', 'description_etat')
    op.drop_column('patients', 'apte')
