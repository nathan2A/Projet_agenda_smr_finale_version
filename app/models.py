"""
Modèles SQLAlchemy – v1 de l'agenda partagé (SMR Carhaix).

OBJECTIF :
Définir les différentes tables utilisées par l'application
d'agenda partagé des professionnels de santé.

Le fichier contient :
    1. Les rôles et statuts disponibles
    2. Les utilisateurs (patients, soignants, administrateurs)
    3. Les chambres et lieux d'intervention
    4. Les types de rendez-vous
    5. Les rendez-vous et leurs relations

Chaque classe représente une entité du modèle de données.

Les relations permettent de savoir :
    - Quel patient est concerné par un RDV (éventuellement aucun)
    - Quels soignants réalisent l'intervention (zéro, un ou plusieurs)
    - Qui a créé le RDV
    - Où et quand se déroule le RDV
    - Quel type d'intervention est prévu

Diagramme UML (à jour depuis la migration 8e4a2c6d9f15, 26/11/2026) :

    Utilisateur  <|--  Soignant  <|--  Administrateur
    Utilisateur  <|--  Patient

    Patient       *    --> 0..1  Chambre        (occupe)
    RDV           *    --> 1     Utilisateur    (créé par)
    RDV           *    --> 0..1  Utilisateur    (annulé par)
    RDV           *    --> *     Soignant       (réalisé par, table rdv_soignants)
    RDV           *    --> 0..1  Patient        (concerne)
    RDV           *    --> 1     TypeRDV        (est de type)
    RDV           *    --> 1     Lieu           (se déroule en)
    Notification  *    --> 1     Utilisateur    (destinataire)
    Notification  *    --> 0..1  RDV            (concerne)

Choix techniques :
- L'héritage est "joined" : une table `utilisateurs` commune, plus une table
  `soignants` et une table `patients` pour les champs propres à chacun.
- L'administrateur est un soignant (comme décidé dans l'équipe) : il n'a pas de
  table à lui, il est reconnu grâce à la colonne `role` de `utilisateurs`.
- Le statut d'un RDV est un simple texte (pas un "enum" PostgreSQL) pour
  simplifier les migrations Alembic.
- Un profil n'est jamais effacé : « supprimer » le passe à actif = False
  (voir app/routers/comptes.py), pour garder l'historique des RDV.
- Toute modification de ce fichier doit être accompagnée d'une migration
  Alembic (alembic revision --autogenerate -m "...").
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Table,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

# Base commune des modèles (app/database.py)
from app.database import Base
from sqlalchemy import Boolean


# --------------------------------------------------------------------------
# Valeurs autorisées (constantes réutilisables dans l'API et l'interface)
# --------------------------------------------------------------------------

# Rôles possibles des utilisateurs de l'application
ROLE_PATIENT = "patient"
ROLE_SOIGNANT = "soignant"
ROLE_ADMINISTRATEUR = "administrateur"


# Statuts possibles d'un rendez-vous
STATUT_PLANIFIE = "planifie"
STATUT_EN_ATTENTE = "en_attente"
STATUT_REALISE = "realise"
STATUT_ANNULE = "annule"

# Regroupement des statuts utilisés dans l'application.
# Attention : cette liste ne constitue pas, à elle seule,
# une contrainte de validation dans la base de données.
STATUTS_RDV = [STATUT_PLANIFIE, STATUT_EN_ATTENTE, STATUT_REALISE, STATUT_ANNULE]


# --------------------------------------------------------------------------
# Utilisateurs
# --------------------------------------------------------------------------

class Utilisateur(Base):
    """
    Classe générale représentant un utilisateur.

    Tous les utilisateurs possèdent :
        - Un identifiant
        - Un nom et un prénom
        - Un login
        - Un mot de passe haché
        - Un rôle
        - Des coordonnées facultatives (date de naissance, email, téléphone)
        - Un indicateur « actif » (faux = profil archivé)

    Les patients, soignants et administrateurs
    héritent de cette classe.
    """

    __tablename__ = "utilisateurs"

    id = Column(Integer, primary_key=True)

    nom = Column(String(100), nullable=False)
    prenom = Column(String(100), nullable=False)

    # Identifiant de connexion. Il reste réservé après archivage du profil,
    # car l'historique des RDV y fait référence.
    login = Column(String(255), nullable=False, unique=True)

    # Seule l'empreinte bcrypt est stockée (voir app/security.py)
    mot_de_passe_hash = Column(String(255), nullable=False)  # jamais en clair
    
    # Coordonnées facultatives (affichées dans les fiches profil)
    date_naissance = Column(Date, nullable=True)
    email = Column(String(255), nullable=True)
    telephone = Column(String(30), nullable=True)

    # Compte actif. Un profil « supprimé » est archivé (actif = False) : il ne
    # peut plus se connecter et disparaît des listes, mais l'historique de ses
    # RDV reste dans la base.
    actif = Column(Boolean, nullable=False, default=True, server_default="true")

    # « patient », « soignant » ou « administrateur » : SQLAlchemy s'en sert
    # pour instancier la bonne sous-classe (héritage polymorphe)
    role = Column(String(30), nullable=False)

    __mapper_args__ = {
        "polymorphic_on": role,
        "polymorphic_identity": "utilisateur",
    }

    def __repr__(self):
        """Représentation lisible pour le débogage, ex. <Patient 12 Jean DUPONT>."""
        return f"<{self.__class__.__name__} {self.id} {self.prenom} {self.nom}>"


# --------------------------------------------------------------------------
# Soignants
# --------------------------------------------------------------------------
class Soignant(Utilisateur):
    """
    Représente un professionnel de santé.

    Hérite des informations de Utilisateur
    et ajoute sa profession.

    Exemples :
        - Kinésithérapeute
        - Infirmier / infirmière (IDE)
        - Enseignant en activité physique adaptée (EAPA)
        - Ergothérapeute

    Un soignant peut être associé à plusieurs RDV.
    """

    __tablename__ = "soignants"

    # Même identifiant que dans la table utilisateurs (héritage « joined »)
    id = Column(Integer, ForeignKey("utilisateurs.id"), primary_key=True)

    profession = Column(String(100), nullable=False)  # kiné, IDE, EAPA, ergo...
    # Équipe de travail : "matin", "apres_midi" ou "jour". Fixe les horaires
    # utilisés par le solveur et par le conflit HORS_HORAIRES
    # (HORAIRES_EQUIPE dans app/services/planification.py). Les kinés ont
    # toujours 9h-18h ; si l'équipe est vide, voir app/conflits.py.
    # Un jour présent dans le planning importé (HoraireSoignant) a priorité.
    equipe = Column(String(20), nullable=True)

    __mapper_args__ = {"polymorphic_identity": ROLE_SOIGNANT}

    # RDV dont ce soignant est l'un des intervenants
    # Relation plusieurs-à-plusieurs : un soignant intervient sur plusieurs RDV,
    # et un RDV peut avoir plusieurs soignants (table d'association rdv_soignants).
    rdvs = relationship("RDV", secondary="rdv_soignants", back_populates="soignants")


# --------------------------------------------------------------------------
# Administrateur
# --------------------------------------------------------------------------
class Administrateur(Soignant):
    """
    Représente un soignant disposant d'un rôle
    d'administrateur.

    Il hérite :
        - Des informations d'Utilisateur
        - Des informations de Soignant

    Particularité :
    Il ne possède pas de table spécifique.

    Les administrateurs sont enregistrés dans
    les tables utilisateurs et soignants.

    Leur rôle permet de les distinguer des
    autres professionnels de santé.

    Cette classe définit leur identité ORM,
    mais les autorisations doivent être vérifiées
    dans les routes de l'API.
    
    Pas de __tablename__ : il utilise les tables `utilisateurs` et `soignants`
    et se distingue par role = 'administrateur'.
    """

    __mapper_args__ = {"polymorphic_identity": ROLE_ADMINISTRATEUR}


# --------------------------------------------------------------------------
# Patients
# --------------------------------------------------------------------------
class Patient(Utilisateur):
    """
    Représente un patient pris en charge au SMR.

    Le patient possède les informations générales
    d'Utilisateur ainsi que :
        - Sa date d'arrivée
        - Sa date de départ prévue
        - Sa chambre éventuelle (aucune = hôpital de jour, onglet « HDJ »)
        - Son aptitude à la pratique (Apte / Inapte) et une description de
          son état, réservées aux soignants (jamais renvoyées par /auth/moi)

    Un patient peut avoir plusieurs rendez-vous.
    """
    __tablename__ = "patients"

    # Même identifiant que dans la table utilisateurs (héritage « joined »)
    id = Column(Integer, ForeignKey("utilisateurs.id"), primary_key=True)
    # Date d'arrivée dans le service
    date_arrivee = Column(Date, nullable=False)
    # Date de départ prévue (peut être inconnue)
    date_depart_prevue = Column(Date, nullable=True)
    # Chambre facultative : un patient peut ne pas (encore) en avoir,
    # notamment en hospitalisation de jour
    chambre_id = Column(Integer, ForeignKey("chambres.id"), nullable=True)
    # Patient autonome. Pas encore pris en compte par le solveur (V1).
    autonome = Column(Boolean, nullable=False, default=False)
    # Apte à la pratique (bouton « Apte / Inapte » des soignants). Reste
    # « Inapte » tant qu'un soignant ne le remet pas « Apte ».
    # Jamais montré au patient lui-même.
    apte = Column(Boolean, nullable=False, default=True, server_default="true")
    # Description de la pathologie / état du patient, visible et modifiable
    # par les soignants uniquement.
    description_etat = Column(Text, nullable=True)

    __mapper_args__ = {"polymorphic_identity": ROLE_PATIENT}

    # patient.chambre : objet Chambre (ou None)
    chambre = relationship("Chambre", back_populates="patients")

    # patient.rdvs : tous les RDV de ce patient, y compris annulés et passés
    rdvs = relationship(
        "RDV", back_populates="patient", foreign_keys="RDV.patient_id"
    )


# --------------------------------------------------------------------------
# Chambres
# --------------------------------------------------------------------------

class Chambre(Base):
    """
    Représente une chambre de l'établissement.

    Chaque chambre possède :
        - Un identifiant
        - Un numéro
        - Un étage

    Le modèle permet d'associer plusieurs patients
    à une même chambre.

    Attention :
    aucune contrainte de capacité ou d'occupation
    temporelle n'est définie ici.
    """

    __tablename__ = "chambres"

    id = Column(Integer, primary_key=True)
    numero = Column(Integer, nullable=False, unique=True)
    etage = Column(Integer, nullable=False)
    # Relation inverse de Patient.chambre
    patients = relationship("Patient", back_populates="chambre")

# --------------------------------------------------------------------------
# Lieux d'intervention
# --------------------------------------------------------------------------

class Lieu(Base):
    """
    Représente un lieu où se déroule une intervention.

    Exemples :
        - Chambre
        - Plateau de kinésithérapie
        - Salle APA
        - Extérieur
        - Salle de consultation

    Les lieux permettent notamment de renseigner
    l'emplacement d'un rendez-vous dans l'agenda.
    """

    __tablename__ = "lieux"

    id = Column(Integer, primary_key=True)
    libelle = Column(String(100), nullable=False, unique=True)

    # Tous les rendez-vous associés à ce lieu
    rdvs = relationship("RDV", back_populates="lieu")


# --------------------------------------------------------------------------
# Types de rendez-vous
# --------------------------------------------------------------------------

class TypeRDV(Base):
    """
    Définit les différentes catégories d'intervention.

    Exemples :
        - Kinésithérapie
        - Activité physique adaptée
        - Ergothérapie
        - Soin infirmier
        - Consultation extérieure

    Chaque type possède une couleur et
    une durée par défaut.

    La couleur permet de distinguer visuellement
    les catégories d'intervention dans l'agenda.
    """

    __tablename__ = "types_rdv"

    id = Column(Integer, primary_key=True)
    # Intitulé unique. Certaines règles reconnaissent un type à son libellé
    # (ex. « Visite », « RDV extérieur » dans routers/rdv.py) : le renommer
    # peut changer le comportement de l'API.
    libelle = Column(String(100), nullable=False, unique=True)
    # Couleur hexadécimale "#RRGGBB" (le format n'est pas vérifié en base)
    couleur = Column(String(7), nullable=False, default="#888888")  # ex. "#3B82F6"

    # Durée habituelle en minutes. Valeur proposée à la création d'un RDV,
    # elle n'impose pas la durée des RDV de ce type.
    duree_par_defaut = Column(Integer, nullable=False, default=30)  # en minutes

    # Relation avec les RDV de ce type
    rdvs = relationship("RDV", back_populates="type")

# --------------------------------------------------------------------------
# Rendez-vous et association RDV <-> soignants
# --------------------------------------------------------------------------

# Table d'association : une ligne par couple (RDV, soignant).
# Supprimer un RDV supprime ses lignes ici (ondelete="CASCADE").
rdv_soignants = Table(
    "rdv_soignants",
    Base.metadata,
    Column("rdv_id", Integer, ForeignKey("rdv.id", ondelete="CASCADE"), primary_key=True),
    Column("soignant_id", Integer, ForeignKey("soignants.id"), primary_key=True, index=True),
)


class RDV(Base):
    """
    Représente une intervention planifiée
    dans l'agenda partagé.

    Un rendez-vous possède :
        - Une date et une heure de début
        - Une date et une heure de fin
        - Un statut
        - Un commentaire facultatif

    Il est associé à :
        - Un créateur
        - Zéro, un ou plusieurs soignants (table rdv_soignants)
        - Zéro ou un patient
        - Un type d'intervention
        - Un lieu

    Un RDV a au moins un patient ou un soignant (vérifié par l'API).
    Un RDV de groupe (plusieurs patients) reste un RDV par patient.
    Un RDV sans patient (ex. staff, transmissions) n'apparaît dans aucun agenda patient.

    Statuts : "planifie" (horaire fixé), "en_attente" (horaire provisoire, à
    placer par le solveur au prochain « Synchroniser »), "realise", "annule".
    """
    __tablename__ = "rdv"

    # Contrainte PostgreSQL : fin strictement après début.
    # Les chevauchements entre RDV ne sont pas interdits en base : ce sont des
    # avertissements calculés par app/conflits.py.
    __table_args__ = (
        CheckConstraint("fin > debut", name="ck_rdv_fin_apres_debut"),
    )

    id = Column(Integer, primary_key=True)
    # Indexé : les agendas filtrent toujours sur une période
    debut = Column(DateTime, nullable=False, index=True)
    fin = Column(DateTime, nullable=False)
    # Une des valeurs de STATUTS_RDV (non vérifié en base)
    statut = Column(String(20), nullable=False, default=STATUT_PLANIFIE)
    # Texte libre. Le frontend y range « Descriptif » et « Préparation
    # antérieure », séparés (voir decouperCommentaire dans adaptateurs.ts)
    commentaire = Column(Text, nullable=True)

    # --------------------------------------------------------------------------
    # Clés étrangères
    # --------------------------------------------------------------------------

    createur_id = Column(Integer, ForeignKey("utilisateurs.id"), nullable=False)
    # Patient concerné, facultatif (RDV entre soignants : staff, transmissions).
    # Les soignants sont dans la table d'association rdv_soignants.
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=True, index=True)
    type_id = Column(Integer, ForeignKey("types_rdv.id"), nullable=False)
    lieu_id = Column(Integer, ForeignKey("lieux.id"), nullable=False)
    # Personne qui a annulé le RDV (vide tant qu'il n'est pas annulé)
    annule_par_id = Column(Integer, ForeignKey("utilisateurs.id"), nullable=True)


    # --------------------------------------------------------------------------
    # Relations SQLAlchemy
    # --------------------------------------------------------------------------

    # rdv.createur : l'utilisateur qui a créé le RDV
    createur = relationship("Utilisateur", foreign_keys=[createur_id])
    # rdv.annule_par : la personne qui a annulé le RDV (None s'il n'est pas annulé)
    annule_par = relationship("Utilisateur", foreign_keys=[annule_par_id])
    # rdv.soignants : liste des soignants, éventuellement vide
    soignants = relationship(
        "Soignant", secondary="rdv_soignants", back_populates="rdvs"
    )
    # rdv.patient : le patient, ou None
    patient = relationship(
        "Patient", back_populates="rdvs", foreign_keys=[patient_id]
    )
    type = relationship("TypeRDV", back_populates="rdvs")
    lieu = relationship("Lieu", back_populates="rdvs")


# --------------------------------------------------------------------------
# Planning des soignants (jour par jour)
# --------------------------------------------------------------------------

class HoraireSoignant(Base):
    """
    Horaires de travail d'un soignant pour UNE date, importés depuis un fichier
    Excel (app/services/planning_soignants.py).

    - debut / fin renseignés : le soignant travaille ce jour-là sur cette plage ;
    - debut / fin vides : le soignant est en repos (ou absent) ce jour-là.

    Une date absente du planning garde les horaires habituels (kiné 9h-18h,
    sinon selon l'équipe). Le solveur, les conflits HORS_HORAIRES et le
    transfert des RDV d'un soignant supprimé lisent cette table.
    """

    __tablename__ = "horaires_soignants"
    __table_args__ = (
        UniqueConstraint("soignant_id", "jour", name="uq_horaires_soignants_soignant_jour"),
        CheckConstraint(
            "(debut IS NULL AND fin IS NULL) OR (debut IS NOT NULL AND fin IS NOT NULL AND fin > debut)",
            name="ck_horaires_soignants_plage",
        ),
    )

    id = Column(Integer, primary_key=True)
    soignant_id = Column(Integer, ForeignKey("soignants.id", ondelete="CASCADE"), nullable=False)
    jour = Column(Date, nullable=False, index=True)
    debut = Column(Time, nullable=True)  # vide = repos
    fin = Column(Time, nullable=True)

    soignant = relationship("Soignant")

    @property
    def repos(self) -> bool:
        return self.debut is None


# --------------------------------------------------------------------------
# Menu de la cantine
# --------------------------------------------------------------------------

class MenuCantine(Base):
    """
    Menu de la cantine (fichier PDF) déposé par l'administrateur et visible par
    tous les utilisateurs connectés (onglet « Menu »). Un seul menu est gardé :
    en déposer un nouveau remplace l'ancien (app/routers/menu.py).
    Le fichier est stocké dans la base pour ne rien avoir à sauvegarder à part.
    """

    __tablename__ = "menus_cantine"

    id = Column(Integer, primary_key=True)
    nom_fichier = Column(String(255), nullable=False)
    contenu = Column(LargeBinary, nullable=False)  # octets du PDF
    taille = Column(Integer, nullable=False)  # en octets
    ajoute_le = Column(DateTime, nullable=False)
    ajoute_par_id = Column(Integer, ForeignKey("utilisateurs.id", ondelete="SET NULL"), nullable=True)

    ajoute_par = relationship("Utilisateur")


# --------------------------------------------------------------------------
# Notifications
# --------------------------------------------------------------------------

class Notification(Base):
    """
    Message destiné à un utilisateur, affiché dans un pop-up à sa prochaine
    connexion ou actualisation (ex. « Ce RDV a été annulé par QUINET Marc »).
    Il disparaît quand l'utilisateur le marque comme lu (« J'ai compris »).
    """

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    # Personne qui doit voir le message
    destinataire_id = Column(Integer, ForeignKey("utilisateurs.id"), nullable=False, index=True)
    # Texte affiché tel quel
    message = Column(Text, nullable=False)
    # RDV concerné (facultatif)
    rdv_id = Column(Integer, ForeignKey("rdv.id", ondelete="CASCADE"), nullable=True)
    # Date de création
    creee_le = Column(DateTime, nullable=False)
    # Vrai une fois le pop-up fermé par le destinataire
    lue = Column(Boolean, nullable=False, default=False, server_default="false")

    destinataire = relationship("Utilisateur", foreign_keys=[destinataire_id])
    rdv = relationship("RDV")
