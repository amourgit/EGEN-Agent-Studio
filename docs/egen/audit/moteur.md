# Audit du moteur agentique (T1.3)

| | |
|---|---|
| **Date** | 19 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Lecture du code et recherche d'usages (qui appelle quoi), recoupées avec l'exécution réelle de la base de référence ([baseline.md](../rapports/baseline.md)) |
| **Questions posées par le plan** | Exécution durable active ? Graphe « orchestrateur » utilisé ? Rapport entre « tâche » et « exécution » (ADR-018) ? Cause du 500 de `/api/chat/message` (F4) ? |

## 1. Schéma mental : les trois chemins d'exécution réels

```
A. Conversation avec un agent               B. Workflow lancé à la main             C. Workflow planifié ou déclenché
   /api/chat/*                                 /api/orchestration/execute              planificateur / déclencheur / webhook
        │                                            │                                       │
        ▼                                            ▼                                       ▼
 ChatSessionManager                          ligne `tasks` (statut queued)          ligne `background_tasks` (PENDING)
 (agents gardés en MÉMOIRE                   + BackgroundTasks de FastAPI           (file PostgreSQL, SKIP LOCKED)
  du processus)                              (dans le processus de l'API)                    │
        │                                            │                                       ▼
        ▼                                            ▼                          travailleur (2 dans le processus de l'API)
 runtime choisi par session                  execute_workflow_background          gestionnaires execute_scheduled_workflow /
 (langgraph | adk | anthropic_managed)               │                            execute_triggered_workflow
        │                                            ▼                                       │
        ▼                                   SimpleWorkflowExecutor  ◄───────────────────────┘
 DeepAgentFactory                           construit un graphe LangGraph selon
 (agent profond + sous-agents)              `strategy_type` du workflow
        │                                   (default_sequential | langgraph_supervisor | langgraph_swarm)
        ▼                                            │
 flux SSE (message/stream)                           ▼
                                            événements (emitter) → table `execution_events` + flux SSE
```

La même file `background_tasks` (chemin C) sert aussi à l'export d'agents, l'indexation de documents, le téléchargement d'images, la génération de code et le clonage de dépôts (10 gestionnaires enregistrés).

### Exemple de bout en bout (chemin B)
1. Un client envoie `POST /api/orchestration/execute` avec `workflow_id` et `input_data`.
2. L'API crée une ligne `tasks` au statut `queued` et répond tout de suite avec `task_id`.
3. FastAPI lance ensuite `execute_workflow_background` **dans le même processus** (aucune file).
4. L'exécuteur lit le workflow, construit le graphe LangGraph (nœuds d'agents, de contrôle, d'approbation) et l'exécute avec un point de sauvegarde PostgreSQL.
5. Chaque étape émet des événements, enregistrés dans `execution_events` et diffusés.
6. À la fin, la ligne `tasks` passe à `completed` avec le résultat ; le client interroge `GET /api/orchestration/tasks/{id}`.
7. **Si le processus de l'API s'arrête entre 3 et 6**, l'exécution est perdue et la ligne `tasks` reste `queued` ou `running` indéfiniment.

## 2. Réponses aux questions du plan

| # | Question | Réponse constatée |
|---|---|---|
| Q1 | L'exécution durable (baux, génération, reprise) est-elle active ? | **Non.** Les migrations 023 à 026 créent les colonnes (`lease_owner`, `lease_expires_at`, `dispatch_key`, `dispatch_state`, `dispatch_generation`, `cancel_requested`, `checkpoint_thread_id`, `runtime_compatibility`, `call_counts`, `last_checkpoint`, `parent_checkpoint` sur `tasks`), mais **aucun module de l'application ne les utilise** (recherche dans tout le backend : seul le test des migrations les cite). Le plan amont (`BRANCH_PLAN_2026-09.md`) décrit cette fonction comme à venir. |
| Q2 | Le graphe « orchestrateur » de `core/workflows/graph.py` est-il utilisé ? | **Non, code mort.** `create_workflow_graph` et `compile_workflow_graph` ne sont appelés nulle part. Le gestionnaire `generate_workflow_code` de `task_handlers.py` porte un `TODO` non implémenté. |
| Q3 | Quel rapport entre « tâche » et « exécution » ? | Il n'y a **pas d'entité unique** : `tasks` (workflows manuels, sans acteur), `workflow_executions` (historique), sessions de chat (agents), `background_tasks` (file), `subagent_jobs`. D'où la décision **ADR-018 révisée** : une entité propre `egen_runs` qui référence l'existant. |
| Q4 | Pourquoi `POST /api/chat/message` répond-il 500 (F4) ? | La route appelle **`agent_instance.invoke(...)` synchrone** (`api/chat/routes.py` ligne 394) sur un agent dont le point de sauvegarde est asynchrone (`AsyncPostgresSaver`) ; LangGraph refuse un appel synchrone depuis la boucle d'événements. Le commentaire de la route indique qu'elle date d'avant l'abstraction des moteurs. **Aucun écran ne l'appelle.** Le chemin à utiliser est le flux (`message/stream`), qui passe par `runtime.stream()` ; l'API `/v1` fera de même. |
| Q5 | Superviseur et essaim : lesquels sont en service ? | En service : les stratégies de workflow `langgraph_supervisor` et `langgraph_swarm` de `official_patterns.py` (bibliothèques officielles) et l'outil `task` de Deep Agents. **Code mort** : `supervisor.py`, `swarm.py` (`SwarmCoordinator`) et `agents/delegation.py` ne sont importés par aucun module ni test. (Mon état des lieux initial les présentait à tort comme actifs : corrigé.) |
| Q6 | Les événements d'exécution sont-ils conservés ? | **Oui.** `core/workflows/events/emitter.py` écrit chaque événement dans `execution_events` (un seul point d'écriture). C'est la base du flux reprenable de T5.4. |
| Q7 | Qui choisit le moteur ? | Chaque **session de chat** a son moteur (`get_runtime(session_runtime)`) ; les workflows passent par l'exécuteur LangGraph. `api/agents/deep_agents.py` appelle le moteur `anthropic_managed` pour la création d'agents hébergés. |
| Q8 | Où vit l'état d'une conversation ? | Les agents sont gardés dans `ChatSessionManager.active_sessions` (**dictionnaire en mémoire** du processus) ; l'historique durable est dans les points de sauvegarde PostgreSQL. Un second processus `api` ne verrait pas la session. |
| Q9 | La file `background_tasks` résiste-t-elle aux pannes ? | **Non.** `_claim_task` passe la tâche à `RUNNING` sans bail ni battement de vie ; si le travailleur disparaît, elle reste `RUNNING` pour toujours (aucune réconciliation au démarrage, ni pour `background_tasks`, ni pour `tasks`). Une erreur du gestionnaire remet la tâche en `PENDING` **immédiatement**, sans attente, jusqu'à `max_retries`. (L'état des lieux initial parlait d'« attente croissante » : faux, corrigé.) |

## 3. Éléments solides à conserver
- `AgentRuntime` et les événements normalisés : abstraction propre, trois implémentations.
- Le claim concurrent de la file (`UPDATE … WHERE id = (SELECT … FOR UPDATE SKIP LOCKED)`) est correct.
- L'exécuteur de workflows et la fabrique d'agents profonds fonctionnent de bout en bout (test de fumée de la base de référence : flux SSE et workflow à 2 agents).
- Les événements d'exécution sont persistés.

## 4. Conséquences pour le plan

| Tâche | Changement |
|---|---|
| ADR-018 | Révisée : `egen_runs` + référence vers l'existant (fait) |
| ADR-006, T3.4 | La file à compléter est `background_tasks`, pas `tasks` ; on ajoute bail, battement de vie, attente croissante, lettres mortes et réconciliation des orphelins (fait) |
| T5.2 | `/v1/runs` passe par la file (gestionnaire `egen_run`), pas par `BackgroundTasks` ; utilise le chemin asynchrone (F4) |
| T3.3 | Les agents de chat doivent pouvoir être reconstruits depuis les points de sauvegarde (état en mémoire constaté) |
| T7.6 | Le durcissement porte sur `official_patterns` (en service), pas sur `supervisor.py` ni `swarm.py` |
| T1.9 | Candidats à suppression : `graph.py`, `supervisor.py`, `swarm.py`, `agents/delegation.py`, `api/mcp/config.py`, `api/schemas.py` (masqué), gestionnaire `generate_workflow_code` (TODO) |
| T4.8 | Les `eval` du moteur (menace M18) sont dans l'exécuteur : voir T1.1 |

## 5. Limites de cet audit
- Je n'ai pas lu en entier `executor.py` (3 305 lignes) : la lecture a porté sur la sélection de stratégie, la construction du graphe, les nœuds de contrôle et les `eval`.
- Les moteurs ADK et Anthropic Managed n'ont pas été exécutés (pas de service ni de clé).
- « Aucun usage » signifie : aucune importation dans `backend/` (hors `tests/`) et aucune dans les tests ; un usage par chargement dynamique de nom de module ne serait pas détecté (aucun `importlib` repéré sur ces modules).
