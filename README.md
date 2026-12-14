# Agenda partagé – SMR de Carhaix

Agenda partagé entre soignants et patients du Service de Soins Médicaux et de Réadaptation (SMR)
de Carhaix (CHU de Brest). Projet « Commande Entreprise », IMT Atlantique, 2026. Données fictives.

- **Patients** : consultent leur agenda, ajoutent leurs visites et RDV extérieurs.
- **Soignants** : gèrent tous les agendas, les unités (U0, U1, Hôpital de Jour), l'annuaire et les
  profils, déclarent un patient Apte / Inapte, et font placer automatiquement les RDV « à planifier »
  par un solveur OR-Tools (bouton « Synchroniser »).
  Leur planning jour par jour (horaires, repos) s'importe depuis Excel dans l'Annuaire
  (voir `docs/planification.md`, section 1 ter).
- **Administrateur** (compte de rôle « administrateur ») : dépose le menu de la cantine (PDF) dans
  l'onglet « Menu », où tout le monde, patients compris, peut le consulter. Un nouveau dépôt
  remplace l'ancien ; le fichier est stocké dans la base (table `menus_cantine`, 10 Mo maximum).

| Partie | Technologies | Où |
| --- | --- | --- |
| Backend | Python, FastAPI, SQLAlchemy, Alembic, OR-Tools | `app/` |
| Base de données | PostgreSQL (lancé avec Docker) | `alembic/versions/`, `data/donnees_v1.xlsx` |
| Frontend | React, TypeScript, Vite, Tailwind, FullCalendar | `frontend/` |
| Scripts utilitaires | données de test, import du planning, diagnostic (voir `scripts/README.md`) | `scripts/` |
| Documentation | manuel utilisateur, documentation du projet, plan de test | `docs/` |

## Prérequis

Git, Python 3.11 ou plus récent, Docker Desktop (démarré), Node.js 18.18 ou plus récent (version LTS
sur https://nodejs.org). Commandes à taper dans un terminal ouvert à la racine du dépôt
(macOS : `python3`, `source .venv/bin/activate` et `cp` au lieu de `copy`).

## Backend (première fois)

```
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

Dans `.env` : mettre `POSTGRES_PASSWORD=dev_password` et une `SECRET_KEY` (longue chaîne aléatoire).

```
docker compose up -d
alembic upgrade head
python scripts/seed.py --oui
python scripts/remplir_equipes.py
uvicorn app.main:app --reload
```

L'API répond sur http://127.0.0.1:8000 ; sa documentation interactive est sur http://127.0.0.1:8000/docs.

## Frontend (première fois, dans un second terminal)

```
cd frontend
npm install
copy .env.example .env
npm run dev
```

Ouvrir http://localhost:5173. Dans `frontend/.env` : `VITE_USE_MOCK=true` pour des données fictives
sans backend (mot de passe `test1234`, ex. identifiant `DUPONT Daniel`), `VITE_USE_MOCK=false`
pour utiliser le backend. Relancer `npm run dev` après toute modification de `.env`.

Comptes de test avec le backend : `a05` (patient), `kine1` (soignant), mot de passe `test1234`.

## Ensuite

À chaque reprise : `docker compose up -d`, activer `.venv`, `uvicorn app.main:app --reload`,
puis `npm run dev` dans `frontend/`. Après un `git pull` : `pip install -r requirements.txt`,
`alembic upgrade head`, et `npm install` dans `frontend/`.

Fonctionnalités, architecture, règles métier, procédures et limites connues : voir la
**Documentation du projet – Agenda partagé SMR Carhaix** (document Word fourni avec le projet).
