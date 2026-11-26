"""
Notifications de la personne connectée (patient ou soignant).

Aujourd'hui : « Ce RDV a été annulé par NOM Prénom. », créées par
POST /rdv/{id}/annuler. L'interface les affiche en pop-up à la connexion et à
chaque actualisation, jusqu'à ce que la personne clique sur « J'ai compris ».
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import models as m
from app import schemas
from app.deps import get_db, utilisateur_courant

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[schemas.NotificationOut])
def mes_notifications(
    db: Session = Depends(get_db),
    utilisateur: m.Utilisateur = Depends(utilisateur_courant),
):
    """Les notifications non lues de la personne connectée, des plus anciennes aux plus récentes."""
    return db.scalars(
        select(m.Notification)
        .options(joinedload(m.Notification.rdv).joinedload(m.RDV.type))
        .where(m.Notification.destinataire_id == utilisateur.id, m.Notification.lue.is_(False))
        .order_by(m.Notification.creee_le, m.Notification.id)
    ).all()


@router.post("/{notification_id}/lue", status_code=204)
def marquer_lue(
    notification_id: int,
    db: Session = Depends(get_db),
    utilisateur: m.Utilisateur = Depends(utilisateur_courant),
):
    """Marque une notification comme lue (elle ne s'affiche plus)."""
    notification = db.get(m.Notification, notification_id)
    if notification is None or notification.destinataire_id != utilisateur.id:
        raise HTTPException(status_code=404, detail=f"Notification {notification_id} introuvable.")
    notification.lue = True
    db.commit()
