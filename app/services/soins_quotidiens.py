"""
Création automatique des soins quotidiens (mode « planification automatique »).

Pour une journée, chaque patient présent reçoit, s'il ne les a pas déjà ce
jour-là (RDV planifié ou en attente) :
    - une toilette ;
    - une séance de kiné, s'il est « Apte ».

Les RDV créés sont « en_attente », SANS soignant ni horaire : le solveur
(app/services/planification.py, option choisir_soignants) choisit ensuite
l'aide-soignante, le kiné et l'heure, toilette d'abord.

Rien n'est validé ici (flush seulement) : la synchronisation enregistre ces RDV
avec le planning, ou les annule (rollback) si le jour est impossible.

Les types et les lieux sont reconnus à leur libellé :
    - type « Toilette… » (durée = sa durée par défaut), lieu « Chambre du patient » ;
    - type « Rdv Kiné plateau » (ou un autre type de kiné / rééducation qui
      n'est pas « en chambre »), lieu « Plateau kiné ».
"""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app.models import RDV, STATUT_EN_ATTENTE, STATUT_PLANIFIE, Lieu, Patient, TypeRDV
from app.services.planification import est_plateau, est_type, est_type_reeducation, est_type_toilette

COMMENTAIRE = "Créé automatiquement (soins quotidiens)."


@dataclass
class SoinsCrees:
    rdvs: list[RDV] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)


def _premier(elements, condition):
    return next((e for e in sorted(elements, key=lambda e: e.id) if condition(e)), None)


def generer_soins_du_jour(db: Session, jour: date, createur_id: int) -> SoinsCrees:
    """Crée (sans valider) les toilettes et séances de kiné manquantes du jour."""
    resultat = SoinsCrees()
    types = db.query(TypeRDV).all()
    lieux = db.query(Lieu).all()

    type_toilette: Optional[TypeRDV] = _premier(types, lambda t: est_type_toilette(t.libelle))
    # « Toilette » contient « toilette » mais pas « kiné » : pas de confusion possible.
    # La séance a lieu au plateau : on préfère « Rdv Kiné plateau » à « Rdv Kiné chambre ».
    kines = [t for t in types if est_type_reeducation(t.libelle) and not est_type_toilette(t.libelle)]
    type_kine: Optional[TypeRDV] = (
        _premier(kines, lambda t: est_type(t.libelle, "plateau"))
        or _premier(kines, lambda t: not est_type(t.libelle, "chambre"))
        or _premier(kines, lambda t: True)
    )
    chambre: Optional[Lieu] = _premier(lieux, lambda l: est_type(l.libelle, "chambre"))
    plateau: Optional[Lieu] = _premier(lieux, est_plateau)

    if type_toilette is None:
        resultat.avertissements.append("Aucun type de RDV « Toilette » : les toilettes ne sont pas créées.")
    if type_kine is None:
        resultat.avertissements.append("Aucun type de RDV « Rdv Kiné plateau » : les séances de kiné ne sont pas créées.")
    if chambre is None and type_toilette is not None:
        resultat.avertissements.append("Aucun lieu « Chambre du patient » : les toilettes ne sont pas créées.")
        type_toilette = None
    if plateau is None and type_kine is not None:
        resultat.avertissements.append("Aucun lieu « Plateau kiné » : les séances de kiné ne sont pas créées.")
        type_kine = None
    if type_toilette is None and type_kine is None:
        return resultat

    patients = (
        db.query(Patient)
        .filter(Patient.actif.is_(True))
        .filter(Patient.date_arrivee <= jour)
        .filter((Patient.date_depart_prevue.is_(None)) | (Patient.date_depart_prevue >= jour))
        .order_by(Patient.id)
        .all()
    )
    debut_jour = datetime.combine(jour, time.min)
    existants = (
        db.query(RDV)
        .options(joinedload(RDV.type))
        .filter(RDV.debut < debut_jour + timedelta(days=1), RDV.fin > debut_jour)
        .filter(RDV.statut.in_([STATUT_PLANIFIE, STATUT_EN_ATTENTE]))
        .filter(RDV.patient_id.isnot(None))
        .all()
    )
    a_une_toilette = {r.patient_id for r in existants if est_type_toilette(r.type.libelle)}
    a_du_kine = {r.patient_id for r in existants if est_type_reeducation(r.type.libelle) and not est_type_toilette(r.type.libelle)}

    def creer(patient: Patient, type_rdv: TypeRDV, lieu: Lieu):
        # Horaire provisoire (seule la durée compte) : le solveur choisit l'heure.
        rdv = RDV(
            debut=debut_jour,
            fin=debut_jour + timedelta(minutes=type_rdv.duree_par_defaut),
            statut=STATUT_EN_ATTENTE,
            commentaire=COMMENTAIRE,
            createur_id=createur_id,
            patient_id=patient.id,
            type_id=type_rdv.id,
            lieu_id=lieu.id,
        )
        db.add(rdv)
        resultat.rdvs.append(rdv)

    for patient in patients:
        if type_toilette is not None and patient.id not in a_une_toilette:
            creer(patient, type_toilette, chambre)
        if type_kine is not None and patient.apte and patient.id not in a_du_kine:
            creer(patient, type_kine, plateau)
    db.flush()
    return resultat
