"""Point d'entrée de l'API FastAPI.
Crée l'application, enregistre les routes de connexion,
de rendez-vous et de référentiel.
"""

from fastapi import FastAPI
from app.routers import referentiel, rdv, auth, comptes, plan, synchronisation, notifications

app = FastAPI()
app.include_router(referentiel.router)
app.include_router(rdv.router)
app.include_router(auth.router)
app.include_router(comptes.router)
app.include_router(plan.router)
app.include_router(synchronisation.router)
app.include_router(notifications.router)

@app.get("/")
def accueil():
    return {"message": "Bonjour, le logiciel fonctionne !"}