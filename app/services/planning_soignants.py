"""
Planning des soignants jour par jour, importé depuis un fichier Excel.

FORMAT DU FICHIER (première feuille) :

    | login  | nom    | prénom | 15/12/2026  | 16/12/2026 | 17/12/2026 | ...
    | as1    | AS1    | Test   | M           | M          | repos      |
    | kine1  | QUINET | Marc   | 9h-18h      | 9h-17h30   |            |

- Ligne 1 : les en-têtes. La colonne « login » désigne le soignant (son login,
  ou « NOM Prénom »). Chaque colonne dont l'en-tête est une date est un jour du
  planning. Les autres colonnes (nom, prénom, profession…) sont ignorées : elles
  servent seulement à la lecture.
- Une ligne par soignant. Chaque case dit ce que fait le soignant ce jour-là :
    * une plage horaire : « 6:30-14:30 », « 06h30-14h30 », « 9h-18h » ;
    * un code d'équipe : M (matin, 6h30-14h30), AM ou S (après-midi, 14h-21h30),
      J (journée, 8h30-16h30) ;
    * repos ou absence : case vide, « R », « repos », « RH », « CA », « congé »,
      « absent », « maladie », « formation ».

L'import est « tout ou rien » : à la moindre erreur (login inconnu, case
illisible), rien n'est enregistré et toutes les erreurs sont listées avec leur
case (ex. « D3 »). Un jour déjà présent dans le planning est remplacé.

Une date absente du planning garde les horaires habituels du soignant (kiné
9h-18h, sinon selon son équipe). Les gardes de nuit (fin après minuit) ne
sont pas prises en charge.
"""

import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import BinaryIO, Optional, Union

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import delete, select, tuple_
from sqlalchemy.orm import Session

from app import models as m
from app.services.planification import HORAIRES_EQUIPE, est_kine

CODES_EQUIPE = {
    "m": "matin", "matin": "matin",
    "am": "apres_midi", "s": "apres_midi", "soir": "apres_midi", "apres-midi": "apres_midi",
    "apres midi": "apres_midi", "apres_midi": "apres_midi",
    "j": "jour", "jour": "jour", "journee": "jour",
}
CODES_REPOS = {"", "r", "repos", "rh", "ca", "conge", "conges", "absent", "absence", "maladie", "formation", "off"}
CODE_PAR_EQUIPE = {"matin": "M", "apres_midi": "AM", "jour": "J"}

# « 6:30-14:30 », « 06h30 - 14h30 », « 9h-18h », « 9-18 »
_PLAGE = re.compile(r"^(\d{1,2})(?:[:h](\d{2})?)?[-–](\d{1,2})(?:[:h](\d{2})?)?$")


def _normaliser(texte) -> str:
    texte = unicodedata.normalize("NFD", str(texte or "")).strip().lower()
    return " ".join("".join(c for c in texte if unicodedata.category(c) != "Mn").split())


def _heure(minutes: int) -> time:
    return time(minutes // 60, minutes % 60)


def lire_case(valeur) -> Optional[tuple[time, time]]:
    """Valeur d'une case -> (début, fin), ou None pour un repos. ValueError si illisible."""
    texte = _normaliser(valeur)
    if texte in CODES_REPOS:
        return None
    if texte in CODES_EQUIPE:
        debut, fin = HORAIRES_EQUIPE[CODES_EQUIPE[texte]]
        return _heure(debut), _heure(fin)
    correspondance = _PLAGE.match(texte.replace(" ", ""))
    if correspondance:
        h1, m1, h2, m2 = correspondance.groups()
        try:
            debut, fin = time(int(h1), int(m1 or 0)), time(int(h2), int(m2 or 0))
        except ValueError:
            raise ValueError(f"heure impossible « {valeur} »")
        if fin <= debut:
            raise ValueError(f"la fin doit être après le début (« {valeur} ») ; les gardes de nuit ne sont pas prises en charge")
        return debut, fin
    raise ValueError(
        f"« {valeur} » n'est pas compris : écrire une plage (ex. 6:30-14:30), "
        "un code d'équipe (M, AM, J) ou repos"
    )


def _date_en_tete(valeur) -> Optional[date]:
    if isinstance(valeur, datetime):
        return valeur.date()
    if isinstance(valeur, date):
        return valeur
    texte = str(valeur or "").strip()
    for format_ in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(texte, format_).date()
        except ValueError:
            pass
    return None


@dataclass
class BilanImport:
    erreurs: list[str] = field(default_factory=list)
    nb_soignants: int = 0
    nb_jours_travailles: int = 0
    nb_jours_repos: int = 0
    du: Optional[date] = None
    au: Optional[date] = None

    @property
    def ok(self) -> bool:
        return not self.erreurs


def importer_planning(db: Session, fichier: Union[str, BinaryIO, bytes], valider: bool = True) -> BilanImport:
    """Lit le fichier Excel et enregistre le planning (tout ou rien)."""
    bilan = BilanImport()
    try:
        source = io.BytesIO(fichier) if isinstance(fichier, bytes) else fichier
        classeur = load_workbook(source, data_only=True, read_only=True)
    except Exception:
        bilan.erreurs.append("Le fichier n'est pas un classeur Excel lisible (.xlsx).")
        return bilan
    feuille = classeur.worksheets[0]
    lignes = list(feuille.iter_rows(values_only=True))
    if not lignes:
        bilan.erreurs.append("La première feuille est vide.")
        return bilan

    en_tetes = lignes[0]
    col_login = next((i for i, v in enumerate(en_tetes) if _normaliser(v) in ("login", "identifiant")), None)
    colonnes_dates = {i: d for i, v in enumerate(en_tetes) if (d := _date_en_tete(v)) is not None}
    if col_login is None:
        bilan.erreurs.append("Colonne « login » introuvable en ligne 1.")
    if not colonnes_dates:
        bilan.erreurs.append("Aucune date en ligne 1 (ex. 15/12/2026) : rien à importer.")
    doublons = {d for d in colonnes_dates.values() if list(colonnes_dates.values()).count(d) > 1}
    for d in sorted(doublons):
        bilan.erreurs.append(f"La date {d:%d/%m/%Y} apparaît dans plusieurs colonnes.")
    if bilan.erreurs:
        return bilan

    soignants = db.scalars(select(m.Soignant).where(m.Soignant.actif.is_(True))).all()
    par_cle: dict[str, m.Soignant] = {}
    for s in soignants:
        par_cle.setdefault(_normaliser(s.login), s)
        par_cle.setdefault(_normaliser(f"{s.nom} {s.prenom}"), s)

    planning: dict[tuple[int, date], Optional[tuple[time, time]]] = {}
    vus: dict[int, int] = {}
    for numero, ligne in enumerate(lignes[1:], start=2):
        cle = ligne[col_login] if col_login < len(ligne) else None
        if _normaliser(cle) == "":
            if any(ligne[i] not in (None, "") for i in colonnes_dates if i < len(ligne)):
                bilan.erreurs.append(f"Ligne {numero} : login manquant.")
            continue
        soignant = par_cle.get(_normaliser(cle))
        if soignant is None:
            bilan.erreurs.append(f"Ligne {numero} : soignant « {cle} » inconnu (login ou « NOM Prénom »).")
            continue
        if soignant.id in vus:
            bilan.erreurs.append(f"Ligne {numero} : {soignant.login} figure déjà en ligne {vus[soignant.id]}.")
            continue
        vus[soignant.id] = numero
        for i, jour in colonnes_dates.items():
            valeur = ligne[i] if i < len(ligne) else None
            try:
                planning[(soignant.id, jour)] = lire_case(valeur)
            except ValueError as erreur:
                bilan.erreurs.append(f"Case {get_column_letter(i + 1)}{numero} ({soignant.login}, {jour:%d/%m/%Y}) : {erreur}.")
    if not planning and not bilan.erreurs:
        bilan.erreurs.append("Aucun soignant dans le fichier.")
    if bilan.erreurs:
        return bilan

    # Tout est valide : on remplace les jours concernés
    db.execute(delete(m.HoraireSoignant).where(
        tuple_(m.HoraireSoignant.soignant_id, m.HoraireSoignant.jour).in_(list(planning))
    ))
    db.add_all(
        m.HoraireSoignant(soignant_id=sid, jour=jour, debut=plage[0] if plage else None, fin=plage[1] if plage else None)
        for (sid, jour), plage in planning.items()
    )
    if valider:
        db.commit()
    else:
        db.flush()

    jours = [j for _, j in planning]
    bilan.nb_soignants = len(vus)
    bilan.nb_jours_repos = sum(1 for p in planning.values() if p is None)
    bilan.nb_jours_travailles = len(planning) - bilan.nb_jours_repos
    bilan.du, bilan.au = min(jours), max(jours)
    return bilan


def generer_modele(db: Session, du: date, nb_jours: int = 14) -> bytes:
    """
    Fichier Excel prêt à remplir : un soignant actif par ligne, une colonne par
    jour, pré-rempli avec le planning déjà importé ou, à défaut, les horaires
    habituels (kiné 9h-18h, sinon le code de son équipe).
    """
    jours = [du + timedelta(days=i) for i in range(nb_jours)]
    soignants = db.scalars(
        select(m.Soignant).where(m.Soignant.actif.is_(True)).order_by(m.Soignant.profession, m.Soignant.nom)
    ).all()
    existants = {
        (h.soignant_id, h.jour): h
        for h in db.scalars(select(m.HoraireSoignant).where(m.HoraireSoignant.jour.between(jours[0], jours[-1])))
    }

    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "Planning"
    feuille.append(["login", "nom", "prénom", "profession", *jours])
    for cellule in feuille[1]:
        cellule.font = Font(bold=True)
        cellule.fill = PatternFill("solid", fgColor="F3E2C7")
        cellule.alignment = Alignment(horizontal="center")
    for i in range(len(jours)):
        feuille.cell(row=1, column=5 + i).number_format = "ddd dd/mm/yyyy"

    for s in soignants:
        cases = []
        for jour in jours:
            h = existants.get((s.id, jour))
            if h is not None:
                cases.append("repos" if h.repos else f"{h.debut:%H:%M}-{h.fin:%H:%M}")
            elif est_kine(s):
                cases.append("9:00-18:00")
            else:
                cases.append(CODE_PAR_EQUIPE.get(s.equipe or "", ""))
        feuille.append([s.login, s.nom, s.prenom, s.profession, *cases])

    feuille.column_dimensions["A"].width = 18
    feuille.column_dimensions["B"].width = 16
    feuille.column_dimensions["C"].width = 14
    feuille.column_dimensions["D"].width = 30
    for i in range(len(jours)):
        feuille.column_dimensions[get_column_letter(5 + i)].width = 15
    feuille.freeze_panes = "E2"

    aide = classeur.create_sheet("Aide")
    for ligne in (
        ["Comment remplir l'onglet Planning"],
        ["Une ligne par soignant, une colonne par jour. Seule la colonne « login » identifie le soignant."],
        ["Plage horaire : 6:30-14:30, 06h30-14h30 ou 9h-18h"],
        ["Codes d'équipe : M = matin (6h30-14h30), AM ou S = après-midi (14h-21h30), J = journée (8h30-16h30)"],
        ["Repos ou absence : case vide, R, repos, RH, CA, congé, absent, maladie, formation"],
        ["Un jour absent du fichier garde les horaires habituels (kiné 9h-18h, sinon selon l'équipe)."],
        ["Les gardes de nuit (fin après minuit) ne sont pas prises en charge."],
    ):
        aide.append(ligne)
    aide["A1"].font = Font(bold=True)
    aide.column_dimensions["A"].width = 100

    sortie = io.BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()

