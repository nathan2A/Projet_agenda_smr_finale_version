"""
deps.py : outils partagés par les routes.

- get_db()             : ouvre/referme la conversation avec la base pour chaque demande.
- utilisateur_courant(): retrouve QUI fait la demande grâce à son jeton de connexion.
- soignant_connecte()  : comme le précédent, mais refuse les patients (accès réservé
                         aux soignants et à l'administrateur, qui est un soignant).
- administrateur_connecte() : réservé à l'administrateur. Utilisé pour déposer ou
                         retirer le menu de la cantine (routers/menu.py) ; la gestion
                         des comptes est ouverte à tous les soignants depuis le 12/11/2026.

Codes d'erreur : 401 = pas connecté, jeton expiré ou compte archivé ;
                 403 = connecté, mais pas le bon rôle.
"""

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session, sessionmaker

from app import models as m
from app.database import engine
from app.security import lire_jeton

# Sessions de l'API. Attention : différente de app.database.SessionLocal (utilisée
# par les scripts), qui a expire_on_commit=False. Ici, après un commit, les objets
# sont relus depuis la base au prochain accès.
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# Indique à FastAPI où se connecter (ça active le bouton "Authorize" dans /docs)
schema_oauth2 = OAuth2PasswordBearer(tokenUrl="auth/connexion")


def get_db():
    """Ouvre une session pour la durée d'une requête, et la ferme ensuite.

    S'utilise en dépendance : `db: Session = Depends(get_db)`. Les routes
    valident elles-mêmes leurs changements (db.commit()) ; sans commit, rien
    n'est enregistré.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def utilisateur_courant(
    jeton: str = Depends(schema_oauth2), db: Session = Depends(get_db)
) -> m.Utilisateur:
    """Retourne l'utilisateur connecté, ou refuse avec l'erreur 401."""
    erreur = HTTPException(
        status_code=401,
        detail="Non connecté, ou session expirée. Connectez-vous à nouveau.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    utilisateur_id = lire_jeton(jeton)
    if utilisateur_id is None:
        raise erreur
    utilisateur = db.get(m.Utilisateur, utilisateur_id)
    if utilisateur is None or not utilisateur.actif:  # profil supprimé : session terminée
        raise erreur
    return utilisateur


def soignant_connecte(
    utilisateur: m.Utilisateur = Depends(utilisateur_courant),
) -> m.Soignant:
    """Réservé aux soignants (l'administrateur en est un). Les patients reçoivent 403."""
    if not isinstance(utilisateur, m.Soignant):
        raise HTTPException(status_code=403, detail="Accès réservé aux soignants.")
    return utilisateur


def administrateur_connecte(
    utilisateur: m.Utilisateur = Depends(utilisateur_courant),
) -> m.Administrateur:
    """Réservé à l'administrateur. Les autres reçoivent 403."""
    if not isinstance(utilisateur, m.Administrateur):
        raise HTTPException(status_code=403, detail="Accès réservé à l'administrateur.")
    return utilisateur
