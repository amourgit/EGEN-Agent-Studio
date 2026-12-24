# Rôles de processus

| | |
|---|---|
| **Statut** | En vigueur depuis T2.5 |
| **Code** | `backend/egen/bootstrap/` (rôles, démarrage, lanceur) ; branchement dans `backend/main.py` (3 lignes) |
| **Vérifications** | Tests unitaires `backend/tests/egen/test_roles.py` ; vérification avec de vrais processus `scripts/egen/check_roles.py` |

## Principe
Le même code peut tourner sous plusieurs **rôles**, choisis par la variable `EGEN_ROLE`. Chaque rôle ne démarre que les fonctions qui lui reviennent. Sans la variable, le rôle est `all` : le comportement est **exactement celui de LangConfig d'origine** (le démarrage d'origine n'est pas touché).

## Les rôles

| Rôle | Fonctions démarrées | Routes HTTP | Port par défaut |
|---|---|---|---|
| `all` (défaut) | Tout : base, points de sauvegarde, MCP, sessions de chat, travailleurs de la file, planificateur, surveillance de fichiers | Toutes | 8780 |
| `api` | Base, enregistrement des gestionnaires de tâches, points de sauvegarde, MCP, sessions de chat | Toutes | 8780 |
| `worker` | Base, gestionnaires, points de sauvegarde, MCP, **travailleurs de la file** | Santé seulement | 8781 |
| `scheduler` | Base, gestionnaires, **planificateur**, surveillance de fichiers | Santé seulement | 8782 |
| `delivery` | (prévu par T5.7) | — | — |
| `migrate` | Applique les migrations puis s’arrête ([migrations.md](migrations.md)) ; `--check`, `--wait` | aucun | aucun |

« Santé seulement » = `/` et `/health/*` ; la documentation interactive (`/docs`, `/redoc`, `/openapi.json`) est retirée.

## Lancer
Depuis `backend/` :
```
python -m egen.bootstrap api       # API complète
python -m egen.bootstrap worker    # traite la file ; ne répond qu'à la santé
python -m egen.bootstrap scheduler # déclenche les planifications
python -m egen.bootstrap all       # comme LangConfig d'origine
```
Options : `--host` (défaut `127.0.0.1`), `--port`, `--reload`. Une valeur de `EGEN_ROLE` inconnue arrête le démarrage avec la liste des valeurs possibles ; `delivery` refuse de démarrer en indiquant la tâche qui l’implémentera.

## Exemple de déploiement séparé
Une API, deux travailleurs, un planificateur (un seul à la fois, voir ci-dessous) : on lance un `api`, deux `worker` et un `scheduler`, qui partagent la même base PostgreSQL.

## Points d'attention
1. **Un seul planificateur à la fois.** Deux processus `scheduler` déclencheraient deux fois chaque planification : le verrou entre planificateurs est prévu par **T3.7**.
2. **Les exécutions lancées par `POST /api/orchestration/execute`** passent encore par les tâches de fond de l'API (héritage de l'amont, voir `audit/moteur.md`) : elles s'exécutent dans le processus `api` tant que T5.2 n'a pas introduit la file pour `/v1`.
3. **Les sessions de chat vivent dans la mémoire du processus `api`** : une seule instance `api` pour l'instant (levé par T3.3).
4. **Démarrage strict (T2.6)** : avec `EGEN_STRICT_STARTUP=true` (valeur par défaut en `staging` et `production`), l'échec de la base, des points de sauvegarde, des gestionnaires de tâches, des travailleurs ou du planificateur **arrête le démarrage**. Sinon (développement), le comportement d'origine est conservé : l'étape est journalisée et le rôle continue sans elle. En démarrage strict, le rôle `all` utilise lui aussi le démarrage du paquet `egen` (et non celui d'origine).
5. **Configuration validée avant le lancement** : voir [variables.md](variables.md).

## Constats faits pendant T2.5
- **`task_queue.enqueue` refuse un type de tâche dont le gestionnaire n'est pas enregistré dans le processus qui met en file.** Dans l'original, l'enregistrement se faisait uniquement au démarrage des travailleurs : un processus sans travailleurs (API ou planificateur) ne pouvait rien mettre en file (erreur « No handler registered for task type … Available types: [] » observée). Le module de rôles enregistre donc les gestionnaires dans **tous** les rôles qui peuvent mettre en file (`api`, `worker`, `scheduler`).
- **Un échec de mise en file laisse un enregistrement d'exécution qui compte dans la limite de concurrence** : après l'erreur ci-dessus, la planification suivante était ignorée (« max concurrent runs reached (1) »). À corriger dans T3.7.
