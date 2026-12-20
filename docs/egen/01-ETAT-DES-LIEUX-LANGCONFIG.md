# État des lieux de LangConfig (base du fork)

| | |
|---|---|
| **Statut** | Constat initial — révision 1, à compléter par la phase P1 |
| **Date** | 18 décembre 2026 |
| **Base examinée** | Commit `eb786cf` (1er octobre 2026), identique au fork à la création |
| **Méthode** | Lecture du code et de la documentation. Le projet n'a **pas** été exécuté et la suite de tests n'a **pas** été lancée à ce stade (tâche T0.5). |

Légende : ✅ constaté dans le code · ⚠️ constaté mais limité · ❓ à vérifier (tâche indiquée) · ❌ absent.

---

## 1. Organisation du dépôt

```
/
├── backend/                 API Python (FastAPI)
│   ├── api/                 routeurs HTTP (agents, chat, workflows, rag, hitl, schedules,
│   │                        triggers, webhooks, tools, skills, memory, projects, hermes, …)
│   ├── core/                moteur : agents, workflows, middleware, runtimes, outils, templates
│   ├── services/            logique métier : fabrique d'agents profonds, MCP, planificateur, audit, …
│   ├── models/              modèles de base de données (36 tables)
│   ├── db/                  connexion, initialisation, données d'amorçage
│   ├── alembic/             migrations (26 fichiers)
│   ├── middleware/          performance, limitation de débit
│   ├── tools/               outils natifs (web, fichiers, mémoire, HTTP, PII, audio)
│   ├── skills/builtin/      compétences intégrées
│   └── tests/
├── src/                     interface React (features : workflows, agents, chat, knowledge,
│                            memory, tools, skills, settings, hermes)
├── src-tauri/               coque d'application bureau (expérimentale)
├── docs/                    documentation amont + docs/egen/ (ce dossier)
├── scripts/                 scripts utilitaires (en-têtes de licence, contrôle de build, advisories)
├── security/                exceptions de dépendances
├── tests/                   tests navigateur de l'assistant Hermes
└── docker-compose.yml       PostgreSQL (pgvector) et Redis uniquement
```

Ordres de grandeur : 689 fichiers ; environ 117 800 lignes de Python ; environ 76 800 lignes de TypeScript ; 295 routes d'API (239 chemins, mesure du 19 décembre) ; 36 tables de base ; 47 fichiers de tests Python.

---

## 2. Le moteur d'agents

### 2.1 Abstraction des moteurs d'exécution ✅
`backend/core/runtimes/base.py` définit `AgentRuntime`. Un moteur sait : préparer un modèle d'agent, créer une session, diffuser les événements d'un message (`stream`), reprendre après une pause d'approbation (`resume`), détruire une session. Il déclare ses capacités (`streaming`, `hitl`, `custom_tools`, `checkpoint_resume`).

Trois implémentations existent : **LangGraph** (par défaut), **Google ADK**, **Anthropic Managed Agents**. Les événements sont normalisés (`text_delta`, `thinking_delta`, `tool_start`, `tool_end`, `tool_artifact`, `subagent_start/end/error`, `custom`, `usage`, `error`, `complete`).

**Conséquence :** c'est le point d'extension le plus propre pour un moteur propre à EGEN.

### 2.2 Fabrique d'agents profonds ✅
`backend/services/deepagent_factory.py` (`DeepAgentFactory.create_deep_agent`) construit un agent avec : modèle (instance configurée pour Claude, chaîne pour les autres), outils de base et de middleware, sous-agents (simples ou compilés à partir d'un workflow), sauvegarde d'état PostgreSQL, magasin de mémoire, interruptions d'approbation, garde-fous (limites de jetons, éviction, résumé), cache, interpréteur QuickJS optionnel, outils de recherche serveur d'Anthropic.

Points notables :
- ✅ Les outils `langconfig_apply_draft` et `codex_run_task` sont **forcés** à l'approbation (`MANDATORY_APPROVAL_TOOLS`).
- ⚠️ Si la création échoue, la fabrique bascule sur un agent ordinaire **sans point de sauvegarde** (donc sans mémoire de conversation ni reprise d'approbation). Le code l'indique lui-même comme un état à ne pas laisser durer. À supprimer ou rendre bloquant (T3.3).
- ⚠️ Les « backends » de stockage (état, magasin, fichiers, vectoriel, composite) sont des classes maison dans le même fichier.

### 2.3 Exécution de workflows ✅
`backend/core/workflows/executor.py` (3 305 lignes, `SimpleWorkflowExecutor`) lit la définition d'un workflow enregistré et construit un graphe LangGraph. Types de nœuds de contrôle constatés : `START_NODE`, `END_NODE`, `CHECKPOINT_NODE`, `OUTPUT_NODE`, `CONDITIONAL_NODE`, `APPROVAL_NODE`, ainsi que des routeurs de boucle.

`backend/core/workflows/graph.py` contient un second graphe, « orchestrateur » (initialiser → exécuter → synthétiser → valider → pause humaine / nouvelle tentative → terminer). **Constaté en T1.3 : code mort** (aucune fonction de `graph.py` n'est appelée ailleurs). Dans `core/task_handlers.py`, un gestionnaire de génération de code porte un `TODO` non implémenté.

### 2.4 Multi-agents ⚠️ (corrigé par T1.3)
- **En service :** les stratégies de workflow `langgraph_supervisor` et `langgraph_swarm`, construites par `core/workflows/official_patterns.py` à partir des bibliothèques `langgraph-supervisor` et `langgraph-swarm` (choix par le champ `strategy_type` du workflow, dans `executor.py`). Et la délégation à des sous-agents par l'outil `task` de Deep Agents.
- **Code mort :** `core/workflows/supervisor.py` (superviseur maison), `core/workflows/swarm.py` (`SwarmCoordinator`) et `core/agents/delegation.py` (délégation par capacités orientée développement logiciel) **ne sont importés par aucun module de l'application ni par aucun test**.
- Dépendances `langgraph-supervisor`, `langgraph-swarm`, `langgraph-bigtool` (non figées par l'amont, figées par le verrouillage du fork).

### 2.5 Middlewares ✅
Dans `core/middleware/` : horodatage, contexte de projet, validation, journalisation, suivi des coûts, résumé, approbation humaine, relance d'outil, masquage de données personnelles (PII), routage de modèle selon la complexité, cache, limitation de débit, test A/B, métriques, sécurité, outils dynamiques, filtrage d'outils par permission / classification / contexte / liste d'autorisation.

⚠️ Plusieurs de ces middlewares sont des composants de bibliothèque ; leur câblage effectif dans les agents n'est pas systématiquement constaté (T1.7).

### 2.6 Persistance de l'exécution ✅
`core/workflows/checkpointing/manager.py` : pool de connexions PostgreSQL, `AsyncPostgresSaver` (checkpoints) et `AsyncPostgresStore` (mémoire longue). Le démarrage **ne s'arrête pas** si les checkpoints échouent (il continue sans).

### 2.7 Exécution durable ❌ (constaté en T1.3, détail dans [audit/moteur.md](audit/moteur.md))
Les migrations 023 à 026 ajoutent des colonnes de bail, de génération, d'annulation et d'historique de tentatives sur la table `tasks`, mais **aucun code de l'application ne les lit ni ne les écrit** (seul le fichier de test des migrations les cite). Conséquences constatées :
- Un workflow lancé par `POST /api/orchestration/execute` s'exécute par les `BackgroundTasks` de FastAPI **dans le processus de l'API** : si le processus s'arrête, l'exécution disparaît et la ligne `tasks` reste en `queued` ou `running` pour toujours (aucune réconciliation au démarrage).
- La file PostgreSQL (`background_tasks`, utilisée pour les exécutions planifiées ou déclenchées, l'indexation, les exports) marque une tâche `RUNNING` sans bail ni battement de vie : si le travailleur disparaît, la tâche reste `RUNNING` pour toujours. Les reprises sur erreur remettent la tâche en `PENDING` **immédiatement, sans attente** (`max_retries`).

---

## 3. Outils et intégrations

| Élément | Constat |
|---|---|
| Outils natifs (`backend/tools/native_tools.py`) | ✅ recherche web, lecture web, lecture / écriture / édition de fichiers, `ls`, `glob`, `grep`, mémoire, calculatrice, requête HTTP, génération d'images, heure, délégation `task`, navigateur Playwright, outils « plateforme » (`langconfig_*`) |
| MCP (`services/mcp_manager.py`) | ⚠️ serveurs lancés comme **sous-processus locaux** (entrée/sortie standard). Pas de transport HTTP constaté. |
| Routeur `api/mcp/config.py` | ⚠️ importe `api.dependencies.get_current_user`, fichier inexistant, et n'est pas branché dans `main.py` : apparemment du code mort (T1.5) |
| `fastapi-mcp` | ❓ présent dans les dépendances ; usage non constaté (T1.5) |
| Transport HTTP « public seulement » (`tools/public_http.py`) | ✅ bloque les adresses privées, épingle les destinations (protection SSRF). ❓ Usage par `http_request` à confirmer. Pour joindre des services internes, une liste blanche explicite sera nécessaire (T4.7). |
| Outils CLI locaux | ⚠️ existent (`cli_tools`) ; contiennent des processus locaux (T4.8) |
| Outils personnalisés | ✅ générateur d'outils en base |
| Harnais Codex local | ⚠️ expérimental, lance une CLI locale ; approbation forcée |
| Hermes | ✅ assistant qui prépare des brouillons (workflow, agent, outil, planning, déclencheur), validés puis appliqués **après approbation** |
| « Cerveau de plateforme » | ⚠️ expérimental, recherche lexicale **en mémoire** |

---

## 4. Déclenchement et planification

| Élément | Constat |
|---|---|
| File de tâches | ✅ stockée dans PostgreSQL (`FOR UPDATE SKIP LOCKED`), priorités, reprises immédiates sans attente (constat T1.3). ⚠️ Démarrée **dans le même processus que l'API** (2 travailleurs). |
| Planificateur | ✅ interroge la base toutes les 30 s, expressions cron, fuseaux horaires, clé d'idempotence, limite de concurrence. ⚠️ Même processus que l'API. |
| Webhooks entrants | ✅ signature HMAC-SHA256 (`X-Webhook-Signature`), comparaison à temps constant. ❓ Anti-rejeu non constaté. |
| Surveillance de fichiers | ✅ avec `watchdog` (optionnel) |
| Événements en temps réel | ✅ SSE (12 points de diffusion constatés). ⚠️ Alimentés par un **bus d'événements en mémoire** (`asyncio.Queue`) : ne fonctionne qu'avec un seul processus. |

---

## 5. Sécurité

| Sujet | Constat |
|---|---|
| Authentification de l'API | ❌ **aucune** couche active constatée. L'amont est conçu pour un usage local. |
| Utilisateurs, organisations | ❌ absents. Les réglages sont une ligne unique en base (`id = 1`). |
| CORS | ⚠️ restreint à `localhost` / `127.0.0.1` (ports 1425 et 5173), en dur |
| Limitation de débit | ⚠️ par adresse IP, **en mémoire** |
| Secrets | ✅ clés des fournisseurs chiffrées en base (`services/encryption.py`, clé `APP_ENCRYPTION_KEY`). ❓ rotation non constatée. |
| Confinement des fichiers | ✅ gestionnaire d'espace de travail avec blocage de la remontée de chemin |
| Journal d'audit | ✅ service et modèle existants. ❓ Couverture à auditer (T1.6). |
| Masquage de données personnelles | ✅ middleware et outil dédiés |
| Approbation humaine | ✅ `interrupt_on` ; ⚠️ une politique de ce qui exige une approbation n'existe que pour 2 outils |
| Sous-processus | ⚠️ MCP et CLI locaux : pas de bac à sable constaté |

---

## 6. Déploiement et exploitation

| Sujet | Constat |
|---|---|
| Fichiers de conteneur (`Dockerfile`) | ❌ **aucun** |
| `docker-compose.yml` | ⚠️ PostgreSQL (pgvector, port hôte 5433) et Redis seulement. Aucun service applicatif. Redis n'est utilisé que comme cache LangGraph optionnel. |
| Installation | Script `backend/scripts/setup.py` (développement local) ; documentation `docs/SETUP.md` |
| Configuration | Fichier `.env` racine ; environ 40 variables (base, clés de modèles, chiffrement, performance, limitation de débit, nettoyage de l'historique, OAuth Google, jetons Git) |
| Sauvegarde | ✅ script `backup_database.py` ; ❓ restauration et test non constatés |
| Santé | ✅ `/`, `/detailed`, `/metrics` (métriques maison). ❌ pas de sondes « vivant / prêt » séparées. |
| Observabilité | ⚠️ journaux texte ; Langfuse en option (❓ chemin d'import à valider avec la version installée) ; ❌ pas d'OpenTelemetry ni de format Prometheus |
| Versions | ⚠️ version `v0.1.0` dans l'historique ; aucune publication |
| Intégration continue | ✅ Ruff ciblé, tests backend avec base de test, audit des dépendances Python et npm, lint / typecheck / build frontend, tests navigateur Hermes |

---

## 7. Interface web

React 19 + TypeScript + Tailwind 4 + Vite 7. Éditeur de graphes React Flow 11 (migration vers la 12 planifiée par l'amont). Constructeur 3D (Three.js). État géré avec Zustand et TanStack Query. Fonctionnalités : workflows, agents, chat, base de connaissances, mémoire, outils, compétences, réglages, Hermes. ❓ Analyse détaillée en T1.2.

---

## 8. Documentation et qualité de l'amont

Points forts : 47 fichiers de tests, portes de qualité documentées (`docs/QUALITY_GATES.md`), politique de sécurité des dépendances, feuille de route détaillée (`docs/BRANCH_PLAN_2026-09.md`), plan de moteur « SaaS » distinct (`docs/plans/`).

Constats mesurés le 19 décembre 2026 sur la base `eb786cf` (détail : [rapports/baseline.md](rapports/baseline.md)) : `ruff`, 731 tests backend, 8 tests navigateur, lint, types, construction et audit Python passent ; un test de fumée de bout en bout (agent, chat en flux, workflow) réussit avec un faux fournisseur. Trois points sont à retenir : `npm audit` échoue (14 paquets, tâche T0.10) ; `alembic upgrade head` ne fonctionne pas sur une base vide, l'installation neuve crée le schéma puis marque la révision ; **l'application ne s'importe pas sans le modèle d'embeddings HuggingFace** ; et l'endpoint de chat sans flux répond 500 (appel synchrone à `AsyncPostgresSaver`).

Limites : le Python n'est pas encore contrôlé par un vérificateur de types ni un formateur en CI ; le Ruff est limité à une liste de fichiers ; certaines fonctions sont étiquetées expérimentales (approbation humaine, Hermes, harnais Codex, coque Tauri).

---

## 9. Synthèse : conserver, adapter, développer, remplacer

| Élément | Décision initiale | Tâches |
|---|---|---|
| Abstraction `AgentRuntime`, événements normalisés | **Conserver** | T7.1 |
| LangGraph, checkpoints PostgreSQL, Deep Agents | **Conserver** | T7.1 |
| Éditeur de workflows et constructeur d'agents | **Conserver, adapter** (client API, identité) | P9 |
| Middlewares | **Conserver, auditer**, câbler selon les besoins | T1.7 |
| File de tâches PostgreSQL, planificateur | **Conserver, adapter** (rôles, baux, verrous) | T3.1, T3.4, T3.7 |
| Bus d'événements | **Remplacer** par un bus interchangeable | T3.2 |
| Limitation de débit | **Remplacer** par une version partagée | T3.6 |
| Authentification, identité, autorisation | **Développer** (ports + adaptateurs) | T4.1 à T4.4 |
| Contrôle de sortie réseau, confinement des processus | **Développer** | T4.7, T4.8 |
| MCP | **Adapter** (ajouter HTTP, serveur MCP) | T5.10, T5.11 |
| API publique stable | **Développer** | T5.1 à T5.6 |
| Webhooks sortants, événements, bus externes | **Développer** | T5.7 à T5.9 |
| Conteneurs, Compose, Kubernetes | **Développer** | P2 |
| Observabilité | **Développer** | P8 |
| Harnais Codex, Tauri, présentations Google, constructeur 3D, cerveau de plateforme | **Désactiver par défaut**, trancher ensuite | ADR-011, T9.8 |
| Anciens exporteurs, code mort | **Supprimer** après audit | T1.9 |

---

## 10. Points à vérifier en priorité (début de P1)

1. Exécution réelle de l'installation et de toute la suite de tests (T0.5).
2. Statut réel de l'exécution durable : baux, génération, reprise (T1.3).
3. Usage de `public_http` par `http_request`, du routeur MCP mort, de `fastapi-mcp` (T1.5).
4. Câblage effectif des middlewares dans les agents (T1.7).
5. Compatibilité de l'import Langfuse avec la version installée (T8.5).
6. Correspondance entre l'entité existante « tâche » et le concept d'exécution (« run ») de l'API `/v1` (T5.2).
