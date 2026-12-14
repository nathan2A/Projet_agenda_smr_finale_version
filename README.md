# Agenda partagé – SMR de Carhaix

Agenda partagé entre soignants et patients du Service de Soins Médicaux et de Réadaptation (SMR)
de Carhaix (CHU de Brest). Projet « Commande Entreprise », IMT Atlantique, 2026.
**Toutes les données sont fictives.**

## Fonctionnalités

- **Patients** : consultent leur agenda de la semaine et leur profil, ajoutent leurs visites et
  leurs RDV extérieurs, consultent le menu de la cantine.
- **Soignants** :
  - gèrent tous les agendas : création, modification, glisser-déposer et annulation de RDV, avec
    avertissements de conflit ;
  - consultent les unités (U0, U1, Hôpital de Jour) et l'annuaire, gèrent les profils, déclarent un
    patient Apte / Inapte ;
  - importent depuis Excel le planning des soignants jour par jour (horaires, repos, congés) ;
  - font placer les RDV « à planifier » par un solveur OR-Tools (bouton **Synchroniser**). En mode
    automatique, Synchroniser crée aussi la toilette puis la séance de kiné de chaque patient.
- **Administrateur** (compte `admin`) : en plus, dépose le menu de la cantine (PDF) dans l'onglet
  **Menu**, visible par tout le monde.

## Organisation du dépôt

| Dossier | Contenu |
| --- | --- |
| `app/` | Backend : Python, FastAPI, SQLAlchemy, solveur OR-Tools |
| `alembic/` | Migrations de la base PostgreSQL (`alembic upgrade head`) |
| `frontend/` | Frontend : React, TypeScript, Vite, Tailwind, FullCalendar (voir `frontend/README.md`) |
| `scripts/` | Scripts utilitaires : données de test, import du planning, diagnostic (voir `scripts/README.md`) |
| `data/` | `donnees_v1.xlsx` : données fictives chargées par `scripts/seed.py` |
| `docs/` | Documentation (voir plus bas) |

## Prérequis

Git, Python 3.11 ou plus récent, Docker Desktop (démarré), Node.js 18.18 ou plus récent
(version LTS sur https://nodejs.org).

Toutes les commandes se tapent dans un terminal ouvert **à la racine du dépôt**. Quand Windows et
macOS diffèrent, les deux sont données.

## Installation (première fois)

### 1. Récupérer le code

```
git clone https://gitlab-df.imt-atlantique.fr/n25taour/logiciel_projet_entreprise.git
cd logiciel_projet_entreprise
git switch version-finale
```

### 2. Backend

```
python -m venv .venv
```

Activer l'environnement : `.venv\Scripts\Activate.ps1` (Windows) ou `source .venv/bin/activate`
(macOS / Linux ; utiliser aussi `python3` au lieu de `python`). Puis :

```
python -m pip install -r requirements.txt
copy .env.example .env
```

(macOS : `cp` au lieu de `copy`.) Dans `.env`, mettre `POSTGRES_PASSWORD=dev_password` (le même
que dans `docker-compose.yml`) et une `SECRET_KEY` générée par :

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Démarrer la base, créer les tables, charger les données de test, lancer l'API :

```
docker compose up -d
alembic upgrade head
python scripts/seed.py --oui
python scripts/remplir_equipes.py
uvicorn app.main:app --reload
```

Vérifier : http://127.0.0.1:8000 répond « Bonjour, le logiciel fonctionne ! » et
http://127.0.0.1:8000/docs présente toutes les routes de l'API.

### 3. Frontend (dans un second terminal)

```
cd frontend
npm install
copy .env.example .env
```

Dans `frontend/.env`, mettre `VITE_USE_MOCK=false` pour utiliser le backend (le modèle contient
`true`, le mode démonstration). Puis :

```
npm run dev
```

Ouvrir http://localhost:5173.

## Configuration : les fichiers `.env`

Les deux fichiers `.env` (racine et `frontend/`) ne sont **jamais versionnés** : chaque poste crée
les siens à partir des `.env.example`. Toute modification demande de relancer `uvicorn` (pour `.env`)
ou `npm run dev` (pour `frontend/.env`). Ne jamais mettre de secret dans `frontend/.env` : ses
variables sont visibles dans le navigateur.

| Configuration | `frontend/.env` | `.env` (racine) | Résultat |
| --- | --- | --- | --- |
| Démonstration | `VITE_USE_MOCK=true` | inutilisé | Données fictives en mémoire, sans backend ni Docker ; perdues au rechargement. |
| Standard | `VITE_USE_MOCK=false`, `VITE_PLANIFICATION_AUTO=false` | — | Vraies données ; Synchroniser place les RDV « à planifier » existants. |
| Auto refusée | `VITE_USE_MOCK=false`, `VITE_PLANIFICATION_AUTO=true` | `PLANIFICATION_AUTO_AUTORISEE=false` | Synchronisation standard et message « non autorisée sur ce serveur ». |
| Automatique | `VITE_USE_MOCK=false`, `VITE_PLANIFICATION_AUTO=true` | `PLANIFICATION_AUTO_AUTORISEE=true` | Synchroniser crée aussi les toilettes et les séances de kiné. |

Détail de chaque variable : section 4.1 bis de la documentation du projet.

## Comptes de test

Mot de passe de tous les comptes : `test1234` (développement uniquement).

| Mode | Identifiants |
| --- | --- |
| Backend réel | `admin` (administrateur) ; `kine1` à `kine3`, `as1` à `as5` (aides-soignantes), `ide1`, `cadre`… (soignants) ; `a01`, `a05`, `b01`… (patients) |
| Démonstration | `DUPONT Daniel` (patient), `QUINET Marc` (kiné), `MADEC Claire` (aide-soignante) |

## Au quotidien

- **Reprise** : démarrer Docker Desktop, `docker compose up -d`, activer `.venv`,
  `uvicorn app.main:app --reload`, puis `npm run dev` dans `frontend/`.
- **Après un `git pull`** : `pip install -r requirements.txt`, `alembic upgrade head`, et
  `npm install` dans `frontend/` ; comparer ses `.env` aux `.env.example`.
- **Repartir de données de test propres** : `python scripts/seed.py --oui` puis
  `python scripts/remplir_equipes.py` (efface toutes les données de la base).

## Documentation (`docs/`)

| Document | Pour qui |
| --- | --- |
| `Manuel utilisateur.docx` | Utilisateurs : se connecter, gérer les RDV, Synchroniser, menu, planning Excel |
| `Documentation_Agenda_SMR_Carhaix.docx` | Développeurs : architecture, installation, `.env`, base de données, API, solveur, procédures |
| `planification.md` | Fonctionnement détaillé du solveur et du planning des soignants |
| `verification/plan_de_test_agenda_smr.xlsx` | Plan de test par configuration et par rôle |
| `verification/planning_personnel_…xlsx` | Exemple de planning du personnel sur 4 semaines, à importer |

## Problèmes fréquents

| Symptôme | Solution |
| --- | --- |
| `SECRET_KEY est absente` au démarrage | Ajouter `SECRET_KEY=…` dans le `.env` de la racine. |
| `password authentication failed` | `POSTGRES_PASSWORD` du `.env` différent de celui de `docker-compose.yml`. |
| `connection refused` sur le port 5432 | Docker Desktop n'est pas démarré, ou `docker compose up -d` n'a pas été lancé. |
| `column … does not exist` | Migrations non appliquées : `alembic upgrade head`. |
| Les données affichées sont fictives | `VITE_USE_MOCK=true` dans `frontend/.env` : passer à `false` et relancer `npm run dev`. |
