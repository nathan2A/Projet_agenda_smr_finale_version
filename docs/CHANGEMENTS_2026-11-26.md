# Changements du 26/11/2026 : Apte / Inapte, HDJ, description de l'état, annulations

À lire par toute l'équipe. **Une migration est à appliquer** (voir « À faire après le pull »).

## À faire après le pull

```bash
docker compose up -d          # PostgreSQL
alembic upgrade head          # nouvelle migration 8e4a2c6d9f15
```

Puis relancer le backend (`uvicorn app.main:app --reload`) et le frontend (`cd frontend && npm run dev`).

## Backend

### Base de données (migration `8e4a2c6d9f15_aptitude_description_notifications`)
- Table `patients` :
  - `apte` (booléen, vrai par défaut) : bouton « Apte / Inapte » des soignants ;
  - `description_etat` (texte, facultatif) : description de la pathologie / état du patient.
- Table `rdv` : `annule_par_id` (personne qui a annulé le RDV).
- Nouvelle table `notifications` (`destinataire_id`, `message`, `rdv_id`, `creee_le`, `lue`).
- `scripts/seed.py` vide aussi la table `notifications`.

### Routes
- `GET /patients` (soignants) : renvoie aussi `apte` et `description_etat`.
  **`GET /auth/moi` ne les renvoie pas** : un patient ne voit jamais ces informations.
- `POST /utilisateurs` : `description_etat` (patient uniquement).
- `PATCH /utilisateurs/{id}` : `apte` et `description_etat` (patient uniquement ; 422 pour un soignant).
- `POST /rdv/{id}/annuler` :
  - enregistre `annule_par_id` ;
  - crée une notification « Ce RDV a été annulé par NOM Prénom. » pour le patient et les soignants
    du RDV, **sauf la personne qui annule** ;
  - `?notifier=false` : pas de notification (utilisé par le retour arrière automatique de l'interface).
- `PATCH /rdv/{id}` : un RDV annulé remis à un autre statut (retour arrière) perd ses notifications non lues.
- Nouveau routeur `app/routers/notifications.py` :
  - `GET /notifications` : notifications non lues de la personne connectée ;
  - `POST /notifications/{id}/lue` : « J'ai compris » (204).

## Frontend

- **Bouton « Apte » / « Inapte »** (maquette 28) : en haut de l'agenda d'un patient vu par un soignant,
  avec le bloc **« Activité »** (page « En cours de développement »). Un clic bascule l'état ;
  le patient reste Inapte jusqu'à ce qu'un soignant le remette Apte. Absent de l'agenda vu par le patient.
- **Patient Inapte** (vues soignant uniquement) : nom en rouge dans l'en-tête de son agenda, sa fiche,
  le pop-up d'information d'un RDV, la liste « À planifier » et la liste des patients du pop-up RDV ;
  bloc rouge dans l'Annuaire ; ligne teintée de rouge dans Unité 0 / Unité 1 / HDJ.
- **Case « Le patient est aujourd'hui inapte à la pratique »** : à cocher pour valider un RDV d'un patient
  inapte, dans « Nouveau RDV », « Modifier le RDV » et au glisser-déposer (pop-up « Patient inapte »).
  Elle n'empêche pas de planifier.
- **Onglet « HDJ »** (« Hôpital de Jour » menu déplié), sous U0 et U1, route `/hdj` : même écran que les
  unités, une ligne par patient présent sans chambre. Les patients créés avec « Aucune (hôpital de jour) »
  y apparaissent (et dans l'Annuaire, section renommée « Hôpital de Jour », sous les Unités 0 et 1).
- **Onglets non développés** : « Activité », « Menu », « Signaler un bug » mènent à l'écran
  « Non développé / Cette page est en cours de développement » (`/activite`, `/menu`, `/signaler-bug`).
- **Description de la pathologie / état du patient** : dans le formulaire de création et de modification
  d'un profil patient, et sur la fiche patient (« Modifier la description » sur place). Soignants uniquement.
- **Pop-up « Ce RDV a été annulé par … »** : à la connexion et à chaque actualisation, jusqu'à
  « J'ai compris ». Il rappelle le type, la date et l'horaire du RDV.
- **Mode mock** : gère tout cela ; deux patients HDJ ajoutés aux données fictives (LE GOFF Bernard, COLIN Odile).

Nouveaux fichiers : `hooks/useAptitude.ts`, `components/rdv/AlerteInapte.tsx`,
`components/ui/PopupAnnulations.tsx`, `pages/PageEnDeveloppement.tsx`, `services/api/notifications.ts`.
