"""
Menu de la cantine (onglet « Menu ») : un fichier PDF déposé par
l'administrateur, visible par tous les utilisateurs connectés (patients compris).

GET    /menu          : informations sur le menu en cours (null s'il n'y en a pas) ;
GET    /menu/fichier  : le PDF lui-même ;
PUT    /menu          : dépose un nouveau menu (remplace l'ancien) — administrateur ;
DELETE /menu          : retire le menu — administrateur.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import models as m
from app import schemas
from app.conflits import nom_affiche
from app.deps import administrateur_connecte, get_db, utilisateur_courant

router = APIRouter(prefix="/menu", tags=["Menu de la cantine"])

TAILLE_MAX = 10 * 1024 * 1024  # 10 Mo


def _menu(db: Session) -> Optional[m.MenuCantine]:
    return db.scalars(select(m.MenuCantine).order_by(m.MenuCantine.ajoute_le.desc())).first()


def _infos(menu: m.MenuCantine) -> schemas.MenuOut:
    return schemas.MenuOut(
        nom_fichier=menu.nom_fichier,
        taille=menu.taille,
        ajoute_le=menu.ajoute_le,
        ajoute_par=nom_affiche(menu.ajoute_par) if menu.ajoute_par else None,
    )


@router.get("", response_model=Optional[schemas.MenuOut], dependencies=[Depends(utilisateur_courant)])
def lire_menu(db: Session = Depends(get_db)):
    """Informations sur le menu en cours, ou null s'il n'y en a pas."""
    menu = _menu(db)
    return _infos(menu) if menu else None


@router.get("/fichier", dependencies=[Depends(utilisateur_courant)])
def telecharger_menu(db: Session = Depends(get_db)):
    """Le PDF du menu, affiché dans le navigateur."""
    menu = _menu(db)
    if menu is None:
        raise HTTPException(status_code=404, detail="Aucun menu n'a été déposé.")
    return Response(
        menu.contenu,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="menu.pdf"', "Cache-Control": "no-store"},
    )


@router.put("", response_model=schemas.MenuOut)
async def deposer_menu(
    fichier: UploadFile = File(...),
    admin: m.Administrateur = Depends(administrateur_connecte),
    db: Session = Depends(get_db),
):
    """Dépose un nouveau menu (PDF, 10 Mo maximum) ; l'ancien est supprimé."""
    contenu = await fichier.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (10 Mo maximum).")
    # On vérifie le contenu (signature « %PDF- »), pas seulement l'extension
    if not contenu.startswith(b"%PDF-"):
        raise HTTPException(status_code=422, detail="Le fichier doit être un PDF.")
    nom = (fichier.filename or "menu.pdf").replace("\\", "/").rsplit("/", 1)[-1][:255]
    db.execute(delete(m.MenuCantine))
    menu = m.MenuCantine(nom_fichier=nom, contenu=contenu, taille=len(contenu), ajoute_le=datetime.now(), ajoute_par=admin)
    db.add(menu)
    db.commit()
    return _infos(menu)


@router.delete("", status_code=204)
def retirer_menu(_: m.Administrateur = Depends(administrateur_connecte), db: Session = Depends(get_db)):
    """Retire le menu : l'onglet « Menu » indique alors qu'aucun menu n'est disponible."""
    db.execute(delete(m.MenuCantine))
    db.commit()
