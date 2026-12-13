"""
Sécurité de l'API : mots de passe et jetons de connexion (JWT).

Ce fichier ne gère pas la connexion elle-même ; il fournit des outils à :
    - app/routers/auth.py : vérifier le mot de passe, créer le jeton ;
    - app/deps.py         : lire le jeton de chaque requête.

Configuration : la variable SECRET_KEY doit être définie dans le fichier .env
(jamais publiée dans GitLab). Sans elle, le serveur refuse de démarrer.

Remarque : un jeton reste valable jusqu'à son expiration. C'est app/deps.py
qui refuse le jeton d'un compte archivé, en vérifiant l'utilisateur en base.
"""

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # le chargement du .env est peut-être fait ailleurs
    # Sans python-dotenv, les variables doivent déjà être dans l'environnement
    pass

# Clé de signature des jetons. Si elle change, tous les jetons en cours
# deviennent invalides (les utilisateurs doivent se reconnecter).
SECRET_KEY = os.getenv("SECRET_KEY")
# Refus de démarrer plutôt que de signer des jetons avec une clé vide
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY est absente de votre fichier .env. "
        "Ajoutez une ligne SECRET_KEY=... (voir le tuto, étape 2)."
    )

# Signature HMAC-SHA256 avec la clé secrète
ALGORITHME = "HS256"
DUREE_JETON_HEURES = 8  # une journée de travail

# --------------------------------------------------------------------------
# Mots de passe
# --------------------------------------------------------------------------

def hacher_mot_de_passe(mot_de_passe: str) -> str:
    """Calcule l'empreinte bcrypt d'un mot de passe, à stocker en base.

    Un sel aléatoire est ajouté à chaque appel : deux utilisateurs avec le
    même mot de passe ont des empreintes différentes. L'opération est à sens
    unique (on ne peut pas retrouver le mot de passe).

    Args:
        mot_de_passe: mot de passe en clair.

    Returns:
        L'empreinte bcrypt, sous forme de texte.
    """
    return bcrypt.hashpw(mot_de_passe.encode(), bcrypt.gensalt()).decode()


# Empreinte d'un mot de passe quelconque, utilisée quand le login est inconnu :
# la vérification prend alors le même temps que pour un vrai compte, ce qui
# empêche de deviner les logins existants en mesurant la durée de la réponse.
HASH_FACTICE = bcrypt.hashpw(b"mot-de-passe-factice", bcrypt.gensalt()).decode()


def verifier_mot_de_passe(mot_de_passe: str, hash_enregistre: str) -> bool:
    """Indique si un mot de passe saisi correspond à l'empreinte enregistrée.

    Args:
        mot_de_passe: mot de passe saisi à la connexion.
        hash_enregistre: empreinte lue dans la table utilisateurs.

    Returns:
        True si le mot de passe est correct ; False s'il est faux ou si
        l'empreinte enregistrée est mal formée.
    """
    try:
        return bcrypt.checkpw(mot_de_passe.encode(), hash_enregistre.encode())
    except ValueError:
        # Mot de passe de plus de 72 octets (refusé par bcrypt 5) ou empreinte
        # mal formée : on considère le mot de passe comme invalide.
        return False


# --------------------------------------------------------------------------
# Jetons JWT
# --------------------------------------------------------------------------

def creer_jeton(utilisateur_id: int) -> str:
    """Crée le jeton de connexion d'un utilisateur, valable DUREE_JETON_HEURES.

    Le jeton contient "sub" (identifiant de l'utilisateur) et "exp" (date
    d'expiration, en UTC). Il est signé, mais pas chiffré : n'y mettre
    aucune donnée confidentielle.

    Args:
        utilisateur_id: identifiant de l'utilisateur qui se connecte.

    Returns:
        Le jeton JWT, à envoyer ensuite dans l'en-tête
        « Authorization: Bearer <jeton> ».
    """
    contenu = {
        # "sub" (subject) : à qui appartient le jeton
        "sub": str(utilisateur_id),
        # "exp" : au-delà, jwt.decode refuse le jeton
        "exp": datetime.now(timezone.utc) + timedelta(hours=DUREE_JETON_HEURES),
    }
    return jwt.encode(contenu, SECRET_KEY, algorithm=ALGORITHME)


def lire_jeton(jeton: str) -> Optional[int]:
    """Vérifie un jeton (signature, expiration) et renvoie l'identifiant qu'il contient.

    Ne vérifie pas que l'utilisateur existe encore ni qu'il est actif :
    c'est le rôle de app/deps.py.

    Args:
        jeton: le JWT reçu dans la requête.

    Returns:
        L'identifiant de l'utilisateur, ou None si le jeton est expiré,
        falsifié, mal formé ou sans champ "sub" valide.
    """
    try:
        contenu = jwt.decode(jeton, SECRET_KEY, algorithms=[ALGORITHME])
        return int(contenu["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
