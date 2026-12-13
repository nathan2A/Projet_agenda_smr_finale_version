"""
Synchronisation de l'agenda (bouton « Synchroniser » de l'interface).

POST /planification/synchroniser : relance le solveur OR-Tools
(app/services/planification.py, classe PlanificateurJournee) pour chaque jour
de la période, puis enregistre les créneaux trouvés.

- Seuls les RDV « en_attente » reçoivent un horaire. Les RDV « planifie »
  (créés à la main ou déjà placés par le solveur) ne sont jamais modifiés :
  ils servent de contraintes fixes.
- Chaque jour est traité séparément : un jour impossible n'empêche pas les
  autres d'être enregistrés. Pour un jour impossible, rien n'est enregistré.
- Un RDV dont un soignant n'a pas d'horaire connu est écarté (et signalé) au
  lieu de bloquer toute la journée.
- Une seule synchronisation à la fois (verrou PostgreSQL) : un second appel
  pendant le calcul reçoit 409, même avec plusieurs processus serveur.
- Si OR-Tools ne peut pas être chargé sur cet ordinateur : 503 avec un
  message clair (le reste de l'application fonctionne normalement).

Mode automatique (`automatique: true`, envoyé quand VITE_PLANIFICATION_AUTO=true
dans frontend/.env, et appliqué seulement si PLANIFICATION_AUTO_AUTORISEE=true dans
le .env du backend ; sinon synchronisation normale, avec un avertissement) :
- crée pour chaque patient présent la toilette et la séance de kiné qui lui
  manquent ce jour-là (app/services/soins_quotidiens.py) ;
- le solveur choisit l'aide-soignante et le kiné des toilettes et rééducations
  sans soignant, et laisse `delai_toilette_reeducation` minutes entre les deux ;
- si la journée est impossible avec ces soins en plus, ils ne sont pas créés et
  la journée est planifiée comme sans le mode automatique (avec un message) ;
- pour aujourd'hui, les soins ne sont créés qu'avant HEURE_LIMITE_SOINS_DU_JOUR :
  une fois la journée commencée, ils ne tiennent plus (repas de 11h à 14h, kinés
  jusqu'à 18h) et la journée serait déclarée impossible.
"""

import os
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app import models as m
from app import schemas
from app.database import engine
from app.deps import get_db, soignant_connecte
from app.services.planification import (
    MESSAGE_SOLVEUR_INDISPONIBLE,
    ORTOOLS_DISPONIBLE,
    ConfigPlanification,
    ConflitConcurrent,
    PlanificateurJournee,
)
from app.services.soins_quotidiens import generer_soins_du_jour

router = APIRouter(prefix="/planification", tags=["Planification"])

# Le mode automatique crée des RDV : c'est le serveur qui l'autorise (variable
# PLANIFICATION_AUTO_AUTORISEE du .env du backend), pas le navigateur. Sans elle,
# une demande `automatique: true` est traitée comme une synchronisation normale
# (comme avant l'option), avec un avertissement dans la réponse.
# app.database charge déjà le .env (load_dotenv) à l'import.
PLANIFICATION_AUTO_AUTORISEE = os.getenv("PLANIFICATION_AUTO_AUTORISEE", "false").strip().lower() == "true"

# Soins quotidiens du jour même : créés seulement avant le début de l'équipe du
# matin. Passé cette heure, il ne reste plus assez de créneaux (ex. à midi :
# 34 séances de kiné à caser entre 14h et 18h) et la journée échouerait.
HEURE_LIMITE_SOINS_DU_JOUR = time(6, 30)

# Le solveur s'arrête si sa meilleure solution n'a pas progressé depuis ce délai
ARRET_SANS_AMELIORATION_SECONDES = 3.0

# Identifiant arbitraire du verrou PostgreSQL « synchronisation en cours »
VERROU_SYNCHRONISATION = 718_204


def _nb_en_attente(db: Session, jour: date) -> int:
    """Nombre de RDV « en_attente » qui touchent ce jour (même partiellement)."""
    debut = datetime.combine(jour, time.min)
    return db.scalar(
        select(func.count(m.RDV.id)).where(
            m.RDV.statut == m.STATUT_EN_ATTENTE,
            m.RDV.debut < debut + timedelta(days=1),
            m.RDV.fin > debut,
        )
    )


def _synchroniser_jour(
    db: Session, jour: date, demande: schemas.SynchronisationDemande, createur_id: int
) -> schemas.JourSynchroniseOut:
    """Lance le solveur sur un jour et enregistre le résultat s'il est valide.

    Aucun RDV n'est placé avant l'heure actuelle (pas_avant). Si un autre
    utilisateur a modifié l'agenda pendant le calcul (ConflitConcurrent), rien
    n'est enregistré et le jour est renvoyé avec le statut "conflit".
    """
    if not demande.automatique:
        return _calculer_et_enregistrer(db, jour, demande, automatique=False)

    maintenant = datetime.now()
    if jour < maintenant.date() or (jour == maintenant.date() and maintenant.time() >= HEURE_LIMITE_SOINS_DU_JOUR):
        # Journée commencée : pas de soins créés. On prévient seulement s'il en manque.
        manquants = len(generer_soins_du_jour(db, jour, createur_id).rdvs)
        db.rollback()  # retire les soins tout juste créés (flush seulement)
        sortie = _calculer_et_enregistrer(db, jour, demande, automatique=True)
        if manquants:
            note = (
                f"{manquants} soins (toilettes, kiné) non créés automatiquement : la journée a déjà "
                f"commencé (création possible jusqu'à {HEURE_LIMITE_SOINS_DU_JOUR:%H:%M}). "
                "Ils seront créés pour les jours suivants ; les ajouter à la main si besoin."
            )
            sortie.message = " ".join(filter(None, [sortie.message, note]))
        return sortie

    soins = generer_soins_du_jour(db, jour, createur_id)  # flush seulement
    sortie = _calculer_et_enregistrer(db, jour, demande, automatique=True)
    if soins.rdvs and sortie.statut not in ("optimal", "faisable"):
        # Impossible avec les soins en plus : on les retire (rollback) et on
        # planifie la journée sans eux. La raison est renvoyée à part
        # (soins_impossibles) pour que l'interface affiche un message d'erreur.
        raison = sortie.message
        db.rollback()
        sortie = _calculer_et_enregistrer(db, jour, demande, automatique=True)
        sortie.soins_impossibles = (
            f"{len(soins.rdvs)} soins (toilettes, kiné) n'ont pas pu être créés. {raison}"
        )
    elif sortie.statut in ("optimal", "faisable"):
        sortie.nb_crees = len(soins.rdvs)
    if soins.avertissements:
        sortie.message = " ".join(filter(None, [sortie.message, *soins.avertissements]))
        sortie.incoherences += [
            schemas.IncoherenceOut(code="SOINS_QUOTIDIENS", gravite="avertissement", message=a)
            for a in soins.avertissements
        ]
    return sortie


def _calculer_et_enregistrer(
    db: Session, jour: date, demande: schemas.SynchronisationDemande, automatique: bool
) -> schemas.JourSynchroniseOut:
    en_attente = _nb_en_attente(db, jour)
    if en_attente == 0:
        return schemas.JourSynchroniseOut(jour=jour, statut="rien_a_planifier")

    config = ConfigPlanification(
        ignorer_rdv_sans_horaire=True,
        pas_avant=datetime.now(),
        # Le bon planning est en général trouvé en quelques secondes : inutile
        # d'attendre les 20 s complètes pour une preuve d'optimalité.
        arret_sans_amelioration_secondes=ARRET_SANS_AMELIORATION_SECONDES,
    )
    if automatique:
        config.choisir_soignants = True
        config.delai_toilette_reeducation_minutes = demande.delai_toilette_reeducation
    planificateur = PlanificateurJournee(db, jour, config)
    resultat = planificateur.planifier()
    sortie = schemas.JourSynchroniseOut(
        jour=jour,
        statut=resultat.statut,
        message=resultat.message,
        nb_en_attente=en_attente,
        incoherences=[schemas.IncoherenceOut(code=i.code, gravite=i.gravite, message=i.message) for i in resultat.incoherences],
        ignores=[schemas.RdvIgnoreOut(**i) for i in resultat.ignores],
    )
    if resultat.solution_valide:
        try:
            sortie.nb_planifies = planificateur.enregistrer(resultat)
        except ConflitConcurrent as erreur:
            sortie.statut = "conflit"
            sortie.message = str(erreur)
    else:
        db.rollback()  # lecture seule, mais on repart d'une transaction propre
    return sortie


@router.post("/synchroniser", response_model=schemas.SynchronisationOut)
def synchroniser(
    demande: schemas.SynchronisationDemande = schemas.SynchronisationDemande(),
    db: Session = Depends(get_db),
    soignant: m.Soignant = Depends(soignant_connecte),
):
    """
    Planifie les RDV en attente de `jours` jours à partir de `du` (aujourd'hui
    par défaut) et enregistre les horaires trouvés. Réservé aux soignants.
    """
    if not ORTOOLS_DISPONIBLE:
        raise HTTPException(status_code=503, detail=MESSAGE_SOLVEUR_INDISPONIBLE)
    avertissement = ""
    if demande.automatique and not PLANIFICATION_AUTO_AUTORISEE:
        demande = demande.model_copy(update={"automatique": False})
        avertissement = (
            "La planification automatique n'est pas autorisée sur ce serveur : synchronisation "
            "normale effectuée (PLANIFICATION_AUTO_AUTORISEE=true dans le .env du backend pour l'activer)."
        )
    du = demande.du or date.today()
    jours = [du + timedelta(days=i) for i in range(demande.jours)]

    # Verrou tenu sur une connexion dédiée pendant tout le calcul
    with engine.connect() as verrou:
        if not verrou.scalar(text("SELECT pg_try_advisory_lock(:cle)"), {"cle": VERROU_SYNCHRONISATION}):
            raise HTTPException(
                status_code=409,
                detail="Une synchronisation est déjà en cours. Réessayez dans quelques secondes.",
            )
        try:
            resultats = [_synchroniser_jour(db, jour, demande, soignant.id) for jour in jours]
        finally:
            verrou.execute(text("SELECT pg_advisory_unlock(:cle)"), {"cle": VERROU_SYNCHRONISATION})
            verrou.commit()

    return schemas.SynchronisationOut(
        du=jours[0],
        au=jours[-1],
        total_planifies=sum(r.nb_planifies for r in resultats),
        total_crees=sum(r.nb_crees for r in resultats),
        avertissement=avertissement,
        total_restants=sum(_nb_en_attente(db, jour) for jour in jours),
        jours=resultats,
    )
