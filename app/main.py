"""Point d'entrée de l'API FastAPI.

Crée l'application et enregistre les 9 routeurs (app/routers/) :
    auth             /auth/...          connexion, « qui suis-je », mot de passe
    referentiel      /patients, /soignants, /types-rdv, /lieux, /chambres
    rdv              /rdv/...           consulter, créer, modifier, annuler des RDV
    comptes          /utilisateurs/...  créer, modifier, archiver des profils
    plan             /plan              chambres et séances en cours (onglet Unité)
    synchronisation  /planification/synchroniser   relance le solveur OR-Tools
    notifications    /notifications     pop-up « Ce RDV a été annulé par … »
    planning_soignants /planning-soignants/...  planning jour par jour (modèle, import Excel)
    menu             /menu              menu de la cantine (PDF déposé par l'administrateur)

Lancement (depuis la racine du projet) : uvicorn app.main:app --reload
Documentation interactive : http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from app.routers import referentiel, rdv, auth, comptes, plan, synchronisation, notifications, planning_soignants, menu

app = FastAPI()
app.include_router(referentiel.router)
app.include_router(rdv.router)
app.include_router(auth.router)
app.include_router(comptes.router)
app.include_router(plan.router)
app.include_router(synchronisation.router)
app.include_router(notifications.router)
app.include_router(planning_soignants.router)
app.include_router(menu.router)

@app.get("/")
def accueil():
    """Vérifie que le serveur répond (aucune connexion nécessaire)."""
    return {"message": "Bonjour, le logiciel fonctionne !"}