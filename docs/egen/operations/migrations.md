# Migrations en production (T2.8, ADR-024)

## 1. Deux chaînes
| Chaîne | Dossier | Table de version |
|---|---|---|
| amont (LangConfig) | `backend/alembic/` | `alembic_version` |
| fork | `backend/egen/migrations/` | `alembic_version_egen` |

La chaîne amont passe toujours en premier.

## 2. Commande
Depuis `backend/`, comme service ponctuel **avant** de démarrer les rôles :
```
python -m egen.bootstrap migrate --wait 60    # applique ; code 0 : à jour, 2 : échec
python -m egen.bootstrap migrate --check      # n'écrit rien ; code 0 : à jour, 1 : sinon, 2 : illisible
```

| État trouvé | Action |
|---|---|
| base vide (`empty`) | extensions, création depuis les modèles et marquage amont dans une transaction, puis chaîne du fork. La chaîne amont ne s'applique pas sur une base vide (constat F2). |
| en retard (`outdated`) | `upgrade head` amont, puis fork, puis création des tables de modèles sans migration |
| à jour (`current`) | rien |
| révision inconnue (`unknown`) | **refus** : la base est plus récente que le code |
| tables sans révision (`unversioned`) | **refus** : voir §5 |

Dans tous les cas, `migrate` crée ou met à jour ensuite les tables de reprise et de mémoire de LangGraph : créées au démarrage par plusieurs rôles à la fois, elles provoquaient des collisions.

Un verrou consultatif PostgreSQL fait attendre toute migration lancée en même temps.

## 3. Garde de démarrage
Avant toute autre étape, chaque rôle compare la base au code.

| Lancement | `outdated`, `unknown` | `empty`, `unversioned`, illisible |
|---|---|---|
| démarrage strict (`EGEN_STRICT_STARTUP`, vrai en staging et production) | refus | refus |
| `EGEN_ROLE` défini, démarrage non strict | refus | avertissement |
| `uvicorn main:app` sans `EGEN_ROLE` et non strict | pas de contrôle (comportement de LangConfig) | pas de contrôle |

## 4. Procédures
**Installation neuve :** base PostgreSQL avec pgvector → `migrate` → démarrer les rôles.

**Mise à jour :** 1. sauvegarder la base ; 2. arrêter tous les rôles ; 3. installer la nouvelle version ; 4. `migrate` ; 5. démarrer. La mise à jour sans interruption n'est pas garantie.

**En cas d'échec :** ne pas démarrer les rôles. Restaurer la sauvegarde et l'ancienne version. Une installation neuve interrompue pendant la chaîne du fork se reprend en relançant `migrate`.

**Base installée par LangConfig** (chaîne amont marquée) : `migrate` la met à jour et ajoute la chaîne du fork sans toucher aux données.

## 5. Base sans révision
Cas typique : base créée par le démarrage de l'application en développement, jamais marquée. `migrate` refuse de deviner sa version.
- Données sans valeur : supprimer la base, la recréer, lancer `migrate`.
- Données à garder : sauvegarder ; identifier la version de LangConfig qui a créé les tables ; `alembic stamp <révision correspondante>` ; puis `migrate`. Marquer `head` **seulement** si les tables viennent exactement de cette version du code : sinon des migrations seraient sautées.

## 6. Ajouter une migration du fork
Depuis `backend/`, créer un fichier dans `egen/migrations/versions/` (modèle `script.py.mako`), `down_revision` = tête actuelle. Tables préfixées `egen_`, sans clé étrangère vers l'amont.

## 7. Vérifier
`python scripts/egen/check_migrations.py` (vrais processus, base jetable) et `backend/tests/egen/test_migrate.py` (`TEST_DATABASE_URL`).
