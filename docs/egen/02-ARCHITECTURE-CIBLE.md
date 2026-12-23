# Architecture cible de la couche agent

| | |
|---|---|
| **Statut** | Spécification cible — révision 1 |
| **Date** | 18 décembre 2026 |
| **Nature** | Tout ce qui est décrit ici est une **cible** à construire, sauf mention « existe ». Les contrats (ports) sont des spécifications, pas du code existant. |

---

## 1. Vue d'ensemble

```
                       Couche C (métier)            Couche B (connecteurs)
                              │                              ▲  │
              API /v1, SSE,   │                              │  │ appels d'outils (MCP HTTP / REST)
              événements,     │                              │  │ conformes au contrat de connecteur
              webhooks, MCP   ▼                              │  ▼
 ┌───────────────────────────────────────────────────────────────────────────┐
 │                       EGEN AGENT STUDIO (couche A)                        │
 │                                                                           │
 │  ┌────────────┐   ┌──────────────┐   ┌───────────────┐   ┌────────────┐  │
 │  │  Gateway   │   │   Travail-   │   │ Planificateur │   │ Livraison  │  │
 │  │ (API /v1,  │   │   leurs      │   │ + déclencheurs│   │ d'événements│ │
 │  │ SSE, MCP,  │   │ (exécutent   │   │ (cron, hooks, │   │ (outbox,   │  │
 │  │ interface  │   │ les agents)  │   │  bus entrants)│   │ webhooks,  │  │
 │  │ web)       │   │              │   │               │   │ bus sortant)│ │
 │  └─────┬──────┘   └──────┬───────┘   └───────┬───────┘   └─────┬──────┘  │
 │        │                 │                   │                 │         │
 │  ══════╧═════════════════╧═══════════════════╧═════════════════╧═══════  │
 │   PORTS (contrats)  Identité · Décision · Secrets · Outils · Événements   │
 │                     Stockage d'artefacts · Connaissance · Audit · Modèles │
 │  ═════════════════════════════════════════════════════════════════════   │
 │                                                                           │
 │  PostgreSQL 16 + pgvector   (données, checkpoints, mémoire, file, outbox) │
 │  [optionnel] Redis · Ollama / modèle local · Prometheus · Grafana         │
 └───────────────────────────────────────────────────────────────────────────┘
```

### Rôles de processus
Le même code s'exécute selon un **rôle** choisi à l'exécution (`EGEN_ROLE`). Chaque rôle peut être répliqué indépendamment.

| Rôle | Ce qu'il fait | Répliquable |
|---|---|---|
| `api` | Reçoit les requêtes HTTP, authentifie, met les exécutions en file, diffuse les événements | Oui |
| `worker` | Prend les tâches en file et exécute les agents | Oui |
| `scheduler` | Déclenche les exécutions planifiées et surveille les déclencheurs | Un actif à la fois (verrou) |
| `delivery` | Envoie les événements sortants (webhooks, bus) à partir de l'outbox | Oui |
| `migrate` | Applique les migrations de base puis s'arrête (tâche ponctuelle) | Non |
| `all` | Tout dans un seul processus (développement, compatibilité LangConfig) | Non |

Détail, commandes et limites actuelles : [operations/roles-de-processus.md](operations/roles-de-processus.md) (implémenté par T2.5 pour `api`, `worker`, `scheduler` et `all`).

---

## 2. Les ports : le contrat avec les autres couches

Un **port** est une interface écrite que la plateforme appelle ; un **adaptateur** est son implémentation. La couche C ou les opérateurs changent d'adaptateur par configuration. Les signatures ci-dessous sont indicatives (Python, `typing.Protocol`) et seront précisées en T4.1 à T4.6.

| Port | Question à laquelle il répond | Adaptateur par défaut | Adaptateurs prévus |
|---|---|---|---|
| **IdentityPort** | « Qui appelle ? » | Jetons de service stockés hachés | Vérification de jetons OIDC/JWT (clés publiques JWKS) ; mode développement sans authentification (explicite, interdit hors développement) |
| **AuthorizationPort** | « Cet acteur peut-il faire cette action sur cette ressource ? » → `autoriser`, `refuser` ou `exiger une approbation` | Autorisations techniques par portée (`runs:create`…) + classes de risque des outils | Adaptateur de la couche C (moteur de politiques métier) |
| **ScopeResolver** | « Dans quel espace de données se place cet appel ? » → une valeur **opaque** (`scope_ref`) | Espace unique | Adaptateur de la couche C (tenants) |
| **SecretProviderPort** | « Quelle est la valeur de ce secret ? » | Variables d'environnement et fichiers (`*_FILE`) | Coffre externe (ex. Vault) |
| **ToolProviderPort** | « Quels outils sont disponibles et comment les appeler ? » | Outils natifs, MCP, import OpenAPI | Connecteurs de la couche B |
| **EventSinkPort** / **EventSourcePort** | « Où publier / d'où recevoir des événements ? » | PostgreSQL (outbox, LISTEN/NOTIFY) | Webhooks, Redis Streams, autres bus |
| **ArtifactStorePort** | « Où stocker les fichiers produits ? » | Système de fichiers | Stockage objet compatible S3 |
| **KnowledgeRetrieverPort** | « Quels documents sont pertinents pour cette question ? » | pgvector | Registre de connaissance externe |
| **AuditSinkPort** | « Où écrire le journal d'audit ? » | Table PostgreSQL chaînée | Export externe (journal système, webhook) |
| **ModelProviderPort** | « Quel modèle appeler, avec quelles limites ? » | Catalogue de modèles existant | Serveurs locaux, passerelles compatibles OpenAI |

### Le contexte d'acteur
Chaque requête porte un **acteur** produit par `IdentityPort` :

```
Actor
  actor_id      identifiant stable (jeton de service ou sujet OIDC)
  actor_type    "service" | "user"
  scopes        liste de portées techniques (ex. runs:create, approvals:resolve)
  scope_ref     valeur opaque fournie par ScopeResolver (aucun sens pour la couche A)
  claims        données opaques issues du jeton (non interprétées)
```

`actor_id` et `scope_ref` sont **recopiés** dans chaque exécution, chaque événement, chaque ligne d'audit et chaque espace de mémoire. La couche A ne les interprète pas : elle les transporte et les isole.

---

## 3. Cycle de vie d'une exécution

États cibles d'une exécution (`run`) :

```
queued ──► running ──► succeeded
              │  ▲
              │  └──────── (reprise) ──────┐
              ├──► waiting_approval ───────┘
              ├──► failed
              ├──► cancelled
              └──► timed_out
```

Chaque changement d'état produit un événement (voir [03-INTERFACES-EXTERNES.md](03-INTERFACES-EXTERNES.md)).

---

## 4. Exemple de bout en bout

**Scénario :** une application de l'écosystème demande à l'agent « analyse-document » de résumer un document, puis un connecteur de la couche B est appelé pour enregistrer le résumé, avec approbation humaine.

| # | Qui | Quoi | Où |
|---|---|---|---|
| 1 | Application | Envoie `POST /v1/runs` avec l'agent visé, l'entrée, une clé d'idempotence, son jeton | Gateway (`api`) |
| 2 | Gateway | Vérifie le jeton (`IdentityPort`) et obtient l'acteur et le `scope_ref` | `api` |
| 3 | Gateway | Demande `AuthorizationPort` : « `runs:create` sur cet agent ? » → autorisé | `api` |
| 4 | Gateway | Enregistre l'exécution (`queued`) et un événement `run.queued` dans l'outbox, **dans la même transaction** | PostgreSQL |
| 5 | Gateway | Répond immédiatement `202` avec l'identifiant d'exécution | `api` |
| 6 | Travailleur | Réserve la tâche avec un bail (verrou limité dans le temps) et passe à `running` | `worker` |
| 7 | Travailleur | Construit l'agent profond (modèle, outils, sous-agents, point de sauvegarde) | `worker` |
| 8 | Agent | Planifie (liste de tâches), délègue au sous-agent « lecteur », lit le document par l'outil de connaissance | `worker` |
| 9 | Agent | Décide d'appeler l'outil `enregistrer_resume` fourni par un connecteur (classe de risque : écriture) | `worker` |
| 10 | Plateforme | Interroge `AuthorizationPort` → `exiger une approbation` ; l'exécution s'arrête (`waiting_approval`), l'état est sauvegardé | `worker` |
| 11 | Delivery | Publie `approval.requested` (webhook signé vers la couche C) | `delivery` |
| 12 | Humain | Valide via `POST /v1/approvals/{id}` (ou l'interface web) | `api` |
| 13 | Travailleur (le même ou un autre) | Reprend depuis le point de sauvegarde et appelle le connecteur avec la clé d'idempotence, l'identifiant de trace et l'échéance | `worker` → couche B |
| 14 | Connecteur | Exécute et répond avec le résultat normalisé | couche B |
| 15 | Agent | Termine ; l'exécution passe à `succeeded` ; événement `run.succeeded` | `worker` |
| 16 | Application | Suit les événements en direct (`GET /v1/runs/{id}/events`) ou reçoit le webhook, puis lit le résultat | `api` / `delivery` |

Si le travailleur s'arrête brusquement à l'étape 8 ou 13, un autre travailleur reprend l'exécution au dernier point de sauvegarde quand le bail expire (T3.4).

---

## 5. Modèle de données (définitif, fixé par T1.10)

Les tables de LangConfig sont conservées. Les ajouts sont gérés par l'environnement de migrations séparé de l'ADR-024 ; **aucune clé étrangère** vers les tables de l'amont (références logiques). Tous les identifiants publics sont des chaînes préfixées et triables (`run_…`, `evt_…`, `apr_…`).

| Table | Colonnes principales | Rôle | Tâche |
|---|---|---|---|
| `egen_api_tokens` | `id`, `name`, `token_prefix`, `token_hash`, `scopes` (liste), `actor_id`, `scope_ref`, `created_by`, `created_at`, `expires_at`, `last_used_at`, `revoked_at` | Jetons de service ; la valeur n'est jamais stockée | T4.1 |
| `egen_runs` | `id`, `target_type` (`agent`/`workflow`), `target_ref`, `status`, `actor_id`, `scope_ref`, `input`, `result`, `error`, `usage`, `budgets`, `deadline_at`, `idempotency_key`, `task_id` (référence logique vers `tasks`), `session_id`, `thread_id`, `job_id` (référence logique vers `background_tasks`), `cancel_requested_at`, `created_at`, `started_at`, `finished_at` | Source de vérité de l'exécution publique (ADR-018) | T5.2 |
| `egen_run_events` | `run_id`, `seq` (croissant par exécution), `type`, `data`, `created_at` | Événements d'une exécution, base du flux reprenable (`Last-Event-ID`) pour les agents **et** les workflows | T5.4 |
| `egen_idempotency_keys` | `actor_id`, `key`, `request_hash`, `status_code`, `response`, `created_at`, `expires_at` | Rejeu des réponses | T5.3 |
| `egen_approvals` | `id`, `run_id`, `tool_name`, `arguments`, `risk_class`, `status`, `requested_at`, `expires_at`, `decided_by`, `decided_at`, `decision`, `edited_arguments` | Demandes d'approbation | T5.5 |
| `egen_outbox` | `id`, `event_id`, `type`, `subject`, `data`, `created_at`, `available_at`, `delivered_at`, `attempts`, `last_error` | Événements à livrer, écrits dans la transaction du changement | T5.7 |
| `egen_webhook_subscriptions` | `id`, `url`, `secret_ref`, `event_types`, `active`, `actor_id`, `scope_ref`, `created_at` | Abonnements sortants | T5.7 |
| `egen_webhook_deliveries` | `id`, `subscription_id`, `event_id`, `attempt`, `status_code`, `error`, `next_attempt_at`, `delivered_at` | Tentatives de livraison, lettres mortes | T5.7 |
| `egen_connectors` | `id`, `connector_id`, `version`, `manifest`, `endpoint`, `auth_ref`, `enabled`, `health`, `health_checked_at`, `created_at` | Registre de connecteurs | T6.2 |
| `background_tasks` (table amont, **colonnes ajoutées**) | `lease_owner`, `lease_expires_at`, `heartbeat_at`, `generation`, `next_attempt_at` ; état `dead` pour les lettres mortes | Bail et reprise de la file | T3.4 |
| `audit_logs` (table amont, **colonnes ajoutées**) | `seq`, `prev_hash`, `row_hash` | Chaînage du journal d'audit existant, au lieu d'une table nouvelle | T4.10 |
| tables vectorielles (T7.5) | `scope_ref`, `project_id`, `embedding_model`, `embedding_dim` en métadonnées | Chaîne de connaissance unique | T7.5 |

Règle : toute table qui contient des données d'exécution porte `actor_id` et `scope_ref`.

## 6. Compatibilité avec l'amont : où va le code

| Contenu | Emplacement | Raison |
|---|---|---|
| Ports, adaptateurs, API `/v1`, outbox, registre de connecteurs, CLI | `backend/egen/` | Isolé du code amont |
| Migrations ajoutées | `backend/alembic/versions/` avec préfixe `egen_` | Même chaîne, identifiables |
| Interface d'administration ajoutée | `src/egen/` | Isolé du code amont |
| Déploiement | `deploy/` | Nouveau |
| Documentation | `docs/egen/` | Isolé de la documentation amont |
| Branchements dans l'existant | Une ligne d'inclusion de routeur dans `main.py`, adaptateurs insérés aux points d'extension | Surface minimale de modification |

Chaque modification d'un fichier amont est listée dans `docs/egen/rapports/modifications-amont.md` (créé en T0.9) pour faciliter la synchronisation.

---

## 7. Choix technologiques cibles

| Besoin | Choix | Alternative documentée |
|---|---|---|
| Langage backend | Python 3.12 | 3.11 et 3.13 supportés par l'amont |
| Frontend | Node 22, Vite | — |
| Base unique | PostgreSQL 16 + pgvector | — |
| File de travail | PostgreSQL (`SKIP LOCKED` + baux) | — |
| Bus interne | PostgreSQL (`LISTEN/NOTIFY` + outbox) | Redis |
| Bus externe (premier adaptateur) | Redis Streams | Kafka, NATS, AMQP sur demande |
| Journaux | JSON structuré | — |
| Traces | OpenTelemetry | Langfuse en option |
| Métriques | Format Prometheus | — |
| Conteneurs | Docker, Compose (principal), Kubernetes (secondaire) | — |
| Proxy inverse | Au choix de l'opérateur (exemple fourni) | — |
| Contrat d'API | OpenAPI 3.1 | — |
| Format d'événements | CloudEvents | — |
| Authentification d'API | Jetons de service + OIDC/JWT | — |

Les justifications sont dans [06-DECISIONS-ARCHITECTURE.md](06-DECISIONS-ARCHITECTURE.md).
