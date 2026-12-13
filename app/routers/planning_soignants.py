"""
Planning des soignants jour par jour (import Excel).

GET  /planning-soignants/modele  : fichier Excel prêt à remplir (soignants
                                   actifs x jours, pré-rempli).
POST /planning-soignants/import  : importe un fichier Excel rempli (tout ou
                                   rien ; les erreurs sont listées par case).

Format du fichier : voir app/services/planning_soignants.py. Réservé aux soignants.
"""

from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app import schemas
from app.deps import get_db, soignant_connecte
from app.services.planning_soignants import generer_modele, importer_planning

router = APIRouter(
    prefix="/planning-soignants",
    tags=["Planning des soignants"],
    dependencies=[Depends(soignant_connecte)],
)

TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo
TYPE_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/modele")
def telecharger_modele(
    du: date = Query(default_factory=date.today),
    jours: int = Query(14, ge=1, le=62),
    db: Session = Depends(get_db),
):
    """Fichier Excel à remplir : un soignant actif par ligne, une colonne par jour."""
    contenu = generer_modele(db, du, jours)
    nom = f"planning_soignants_{du:%Y-%m-%d}.xlsx"
    return Response(contenu, media_type=TYPE_XLSX, headers={"Content-Disposition": f'attachment; filename="{nom}"'})


@router.post("/import", response_model=schemas.ImportPlanningOut)
async def importer(fichier: UploadFile = File(...), db: Session = Depends(get_db)):
    """Importe le planning. `ok` faux : rien n'est enregistré, voir `erreurs`."""
    contenu = await fichier.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (5 Mo maximum).")
    bilan = importer_planning(db, contenu)
    if not bilan.ok:
        db.rollback()
    return schemas.ImportPlanningOut(
        ok=bilan.ok,
        erreurs=bilan.erreurs[:50],
        nb_erreurs=len(bilan.erreurs),
        nb_soignants=bilan.nb_soignants,
        nb_jours_travailles=bilan.nb_jours_travailles,
        nb_jours_repos=bilan.nb_jours_repos,
        du=bilan.du,
        au=bilan.au,
    )
