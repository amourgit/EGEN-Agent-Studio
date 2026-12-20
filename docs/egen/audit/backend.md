# Audit du backend (T1.1)

| | |
|---|---|
| **Date** | 19 décembre 2026 |
| **Base examinée** | `eb786cf` (état du code du fork au moment de la mesure : les ajouts `backend/egen/` sont exclus des mesures de LangConfig) |
| **Méthode** | Inventaires **générés** par script (rejouables) + lecture ciblée du code. Les chiffres ci-dessous viennent des scripts ; les jugements viennent de la lecture. |
| **Fichiers générés** | [routes.csv](routes.csv) (`scripts/egen/inventory_routes.py`) · [backend-inventaire.md](backend-inventaire.md) (`scripts/egen/inventory_backend.py`) |

## 1. Chiffres clés

| Mesure | Valeur |
|---|---|
| Code Python du backend (hors tests, migrations, scripts, exemples) | 84 791 lignes de code, 266 fichiers |
| Routes HTTP | **295** couples (méthode, chemin) sur **239 chemins** |
| Dont en écriture (POST, PUT, PATCH, DELETE) | 146 |
| Dont **avec authentification** | **0** |
| Dont appelées par un écran de l'interface (rattachement via le client `api-client.ts`, voir [frontend.md](frontend.md)) | 162 ; 133 non repérées |
| Tables de base de données | 36 (37 avec la table de version Alembic) |
| Migrations | 26 fichiers, de `dbbae99c3f1c` (initiale) à `026_subagent_jobs` |
| Services | 33 fichiers dans `backend/services/` |

Les 295 routes se répartissent en 149 GET, 100 POST, 30 DELETE, 9 PATCH, 7 PUT.

## 2. Architecture en couches constatée

```
 main.py (racine)  ──►  api/  ──►  core/  ◄──►  services/  ──►  models/  ──►  db/
                          │          │              │
                          └──────────┴──► schemas/  tools/ (outils natifs)
```

Matrice mesurée des importations (détail dans l'inventaire) :
- `api` → `models` (98 importations), `services` (58), `core` (43), `db` (36) : couche d'entrée, sans surprise.
- **`core` ↔ `services` : dépendance circulaire** (37 importations de `core` vers `services`, 15 en sens inverse).
- **Sens inverses** : `services` → `api` (4), `models` → `core` (4), `db` → `core` (3).

**Conséquences pour le fork :**
1. Le code ajouté dans `backend/egen/` respecte un seul sens : `egen` peut importer le code amont, **le code amont n'importe `egen` que par un point de branchement unique** (le routeur et les adaptateurs). Cela évite d'aggraver le couplage.
2. On ne refactore pas les cycles de l'amont : ils compliqueraient les synchronisations (voir [synchronisation-amont.md](../operations/synchronisation-amont.md)).

## 3. Routes

### 3.1 Répartition (voir [routes.csv](routes.csv) pour le détail)

| Module | Routes | Écriture | Appelées par un écran |
|---|---:|---:|---:|
| `api.workspace.routes (fichiers de travail)` | 33 | 11 | 20 |
| `api.workflows.routes` | 22 | 11 | 16 |
| `api.chat.routes` | 19 | 12 | 11 |
| `api.system.settings` | 18 | 8 | 14 |
| `api.skills.routes` | 16 | 10 | 7 |
| `api.tools.routes (outils personnalisés)` | 11 | 7 | 11 |
| `api.workflows.execution (orchestration)` | 11 | 3 | 4 |
| `api.agents.deep_agents` | 9 | 5 | 6 |
| `api.knowledge.rag`, `api.triggers.routes` | 9 chacun | 5 et 6 | 8 et 9 |
| 28 autres modules | 1 à 8 | | |

### 3.2 Constats

| # | Constat | Gravité | Tâche |
|---|---|---|---|
| R1 | **Aucune** des 295 routes n'exige d'authentification (confirmé par inspection des dépendances de chaque route). Cela inclut la documentation interactive (`/docs`, `/redoc`, `/openapi.json`). | Critique | T4.1 à T4.3 |
| R2 | Routes de **gestion des secrets** ouvertes : `GET/POST /api/settings/api-keys`, `DELETE /api/settings/api-keys/{provider}`, `POST /api/settings/reset`. | Critique | T4.3, T4.9 |
| R3 | Routes de **parcours et d'écriture de fichiers du serveur** : `GET /api/settings/browse-directories` (liste les dossiers de n'importe quel chemin, point de départ : le dossier personnel), 11 routes d'écriture dans `api.workspace.routes` (création, suppression, indexation de fichiers). | Haute | T4.8 |
| R4 | `POST /api/codex/runs` lance une **CLI locale** (harnais Codex), mais **les routes Codex, Hermes et cerveau de plateforme sont fermées par défaut** (`ENABLE_EXPERIMENTAL_LOCAL_APIS` à faux et appelant limité à la boucle locale : constat de T1.6). Risque seulement si l'option est activée. | Faible par défaut | T4.8, ADR-011 |
| R5 | `POST /api/custom-tools/{id}/test` exécute un outil créé par l'utilisateur. Les outils sont construits à partir de **gabarits** (aucun `exec` arbitraire constaté dans `core/tools`), mais certains gabarits émettent des requêtes HTTP : voir T1.5. | Moyenne | T1.5, T4.7 |
| R6 | Routes d'approbation humaine (`/api/hitl/*`) **non utilisées par l'interface** et sans authentification : n'importe qui pourrait approuver une action. | Haute | T4.3, T5.5 |
| R7 | `POST /api/webhooks/trigger/{trigger_id}` : seule route avec contrôle de signature (HMAC), mais pas d'anti-rejeu constaté. | Moyenne | T4.12 |
| R8 | Routes de **débogage** livrées en production (`/api/debug/...`, dont `emit-test-subagent-events`). | Moyenne | T4.3, T9.8 |
| R9 | Routes **de santé** sous `/health/` (et non `/api/health`) : `/health/`, `/health/detailed`, `/health/metrics` ; pas de sonde « prête / vivante » séparée. | Faible | T8.4 |
| R10 | 16 modules n'ont **aucune** route appelée par un écran : `api.agents.routes`, `api.audio.routes`, `api.auth.google`, `api.hitl.routes`, `api.images.routes`, `api.memory.routes`, `api.models.capabilities`, `api.pii_profiles.routes`, `api.presentations.routes`, `api.presets.actions`, `api.schemas.routes`, `api.system.health`, `api.webhooks.routes`, `api.workflows.checkpoints`, `fastapi.applications`, `main`. Certains sont des interfaces destinées à des clients externes (webhooks, approbations, OAuth) ; les autres sont des candidats à la suppression ou à la protection renforcée. Classement détaillé : T1.9. | Information | T1.9 |
| R11 | `eval()` sur des expressions de workflow (nœuds conditionnels et boucles) avec « builtins » vides : contournable. Aussi présent dans le générateur de code (`core/codegen/langgraph.py`). | Haute | T4.8 (menace M18) |
| R12 | **Code mort confirmé** : 8 routes sont déclarées mais **non montées** sur l'application (299 déclarations par analyse statique = 291 routes montées + 8) : 7 dans `api/mcp/config.py` (importe `api.dependencies.get_current_user`, module inexistant, le fichier ne s'importerait pas) et 1 dans `api/schemas.py`, fichier **masqué** par le paquet du même nom `api/schemas/` (Python importe le paquet en priorité : le fichier n'est jamais chargé). À supprimer ou à reprendre proprement (T1.9). | Faible | T1.9 |

### 3.3 Vérification de l'inventaire
L'inventaire des routes montées (295 lignes, dont 4 de documentation FastAPI) a été recoupé avec un décompte statique des décorateurs de route dans `backend/api/` et `main.py` : 299 déclarations, soit 291 routes montées plus 8 non montées (R12). Aucun écart inexpliqué.

## 4. Processus et cycle de vie

Constaté lors de la base de référence ([baseline.md](../rapports/baseline.md), F7) : l'API, deux travailleurs de file, le planificateur, le gestionnaire de sessions de chat, le gestionnaire MCP et les points de sauvegarde LangGraph démarrent dans **un seul processus** (`main.py`, fonction de cycle de vie). L'initialisation de LlamaIndex (et donc du modèle d'embeddings) est faite **à l'importation** (F3).

Services qui gardent leur état **en mémoire** (donc incompatibles avec plusieurs répliques) : `event_bus.py`, `token_tracking_service.py`, le cache de sessions de `chat_session_manager.py`, l'index de `platform_brain_service.py`. Le limiteur de débit (`middleware/rate_limit`) aussi.

Services qui lancent des **processus locaux** : `codex_harness.py` (10 appels), `git_repository_service.py` (6 appels à `git`, via `subprocess.run`), `mcp_manager.py` (5, serveurs MCP en entrée/sortie standard).

## 5. Données

36 tables, regroupées par domaine (la liste complète avec colonnes est dans l'inventaire) :

| Domaine | Tables |
|---|---|
| Agents et conversations (4) | `deep_agent_templates`, `agent_exports`, `chat_sessions`, `session_documents` |
| Workflows (9) | `workflow_profiles`, `workflow_versions`, `workflow_executions`, `workflow_schedules`, `scheduled_run_logs`, `workflow_triggers`, `trigger_logs`, `workflow_evaluations`, `workflow_evaluation_cases` |
| Exécution et tâches (4) | `tasks`, `background_tasks`, `subagent_jobs`, `execution_events` |
| Connaissance, fichiers, projets (6) | `context_documents`, `workspace_files`, `file_versions`, `search_history`, `projects`, `directives` |
| Outils et compétences (5) | `custom_tools`, `tool_execution_logs`, `skills`, `skill_executions`, `custom_output_schemas` |
| Intégrations et modèles (6) | `local_models`, `oauth_tokens`, `git_repositories`, `presentation_jobs`, `hermes_drafts`, `pii_profiles` |
| Système (2) | `settings` (39 colonnes, une seule ligne), `audit_logs` |

Constats :
- **D1** Aucune table ne porte de notion d'acteur ou d'espace de données (`actor_id`, `scope_ref`) : à ajouter (T4.5).
- **D2** `tasks` (26 colonnes) est l'entité d'exécution candidate pour `/v1/runs` (ADR-018, T1.3 à confirmer).
- **D3** `execution_events` existe (8 colonnes) : base probable des événements reprenables (T5.4, à confirmer en T1.3).
- **D4** `audit_logs` (17 colonnes) existe : à étendre avec le chaînage (T4.10).
- **D5** `oauth_tokens` et `settings` contiennent des secrets : chiffrement à vérifier en T1.6.

## 6. Migrations

26 fichiers (inventaire complet dans [backend-inventaire.md](backend-inventaire.md)). Les migrations 023 à 026 ajoutent l'exécution durable (propriété de tâche, génération, évaluations de workflows, tâches de sous-agents en arrière-plan). **La migration initiale ne reconstruit pas une base vide** (F2 de la base de référence) : l'installation neuve crée le schéma depuis les modèles puis marque la révision courante (T2.8).

## 7. Services (33)
Liste complète dans l'inventaire. Les plus volumineux : `deepagent_factory` (1 181 lignes), `presentation_service` (771), `context_retrieval` (681), `codex_harness` (620), `mcp_manager` (617), `context_document_indexer` (604), `export_service` (644), `workspace_manager` (555), `hermes_service` (548), `platform_brain_service` (515), `context_window_manager` (517).

## 8. Ce que cet audit change dans le plan
- T4.8 : remplacement des `eval` (menace M18) ajouté.
- T1.9 doit classer les routes jamais appelées par l'interface (à retirer, à protéger ou à garder pour des clients externes).
- T1.3 doit confirmer D2 et D3.
- T1.6 doit vérifier D5 et passer en revue R2 à R4.

## 9. Limites de cet audit
- Les colonnes `sensible` (mots-clés dans le chemin), `litteral_dans_src` et `zones_interface` (recherche de chemins et d'appels de méthodes dans `src/`) du CSV sont des **heuristiques** : elles orientent, elles ne prouvent pas (un chemin construit dynamiquement n'est pas repéré).
- Je n'ai pas lu les 84 791 lignes : la lecture a porté sur le démarrage, les routes sensibles, l'exécuteur, la fabrique d'agents, les services de sécurité. Les autres modules sont décrits par leurs inventaires.
- Les routes montées dynamiquement après le démarrage (s'il y en a) ne figurent pas dans l'inventaire.
