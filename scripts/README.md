# Scripts utilitaires

Petits programmes à lancer à la main, **depuis la racine du dépôt**, environnement virtuel
activé et Docker démarré (ils lisent le `.env` de la racine). Exemple :

```
python scripts/seed.py --oui
```

Ils fonctionnent aussi lancés depuis un autre dossier : chacun ajoute la racine du dépôt
au chemin de Python pour trouver `app/`.

## Mise en place des données (développement)

| Script | Rôle | Modifie la base ? |
|---|---|---|
| `seed.py` | Vide les tables puis les remplit depuis `data/donnees_v1.xlsx` (mot de passe des comptes : `test1234`). `--oui` évite la confirmation. | **oui, efface tout** |
| `remplir_equipes.py` | Donne une équipe (matin / après-midi) aux soignants de test. À relancer après `seed.py`. `--simulation` pour voir sans enregistrer. | oui |
| `preparer_planification_auto.py` | Ajoute ce qu'il faut à la planification automatique (type « Toilette », aides-soignantes…). Appelé par `seed.py`. `--simulation` disponible. | oui (ajouts seulement) |
| `importer_planning.py` | Importe le planning des soignants depuis un Excel, ou crée le modèle avec `--modele fichier.xlsx [AAAA-MM-JJ] [nb_jours]`. | oui (import) |

## Planification et diagnostic

| Script | Rôle | Modifie la base ? |
|---|---|---|
| `test_planification.py` | Calcule le planning d'une journée et l'affiche. | non |
| `exemple_planification.py` | Exemple commenté du planificateur, enregistre après validation. | après confirmation |
| `reinitialiser_agenda_test.py` | Supprime **tous** les RDV, crée une demande par patient présent le jour de test et la fait planifier par OR-Tools. | **oui, efface tous les RDV** |
| `afficher_rdv.py` | Affiche les RDV d'une journée sous forme de tableau. | non |
| `diagnostic_agenda.py` | Diagnostic rapide de la base et du solveur. | non |
