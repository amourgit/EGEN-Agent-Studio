# Interfaces externes de la couche agent

| | |
|---|---|
| **Statut** | Spécification cible — révision 1 |
| **Date** | 18 décembre 2026 |
| **But** | Définir **toutes** les façons dont la couche A reçoit des demandes et agit vers l'extérieur, y compris celles que LangConfig n'avait pas. Les contrats précis (schémas) seront figés en T5.1 et T6.1. |

Légende : ✅ existe dans LangConfig · ⚠️ existe en partie · 🔨 à construire.

---

## 1. Inventaire des interfaces

### 1.1 Entrantes (quelqu'un demande quelque chose à la couche A)

| Interface | Usage | État | Tâche |
|---|---|---|---|
| API interne `/api/...` (295 routes, 239 chemins) | Interface web et administration historique | ✅ (sans authentification) | T4.3 (la sécuriser) |
| **API publique `/v1`** | Lancer, suivre, annuler des exécutions ; approbations ; gérer agents et workflows | 🔨 | T5.1–T5.6 |
| Flux SSE | Suivre une exécution en direct | ⚠️ (bus en mémoire, non reprenable) | T3.2, T5.4 |
| Webhooks entrants | Déclencher un workflow depuis un système tiers | ⚠️ (signature oui, anti-rejeu non constaté) | T4.12 |
| Planificateur (cron) | Déclenchement périodique | ✅ | T3.7 |
| Surveillance de fichiers | Déclenchement sur modification | ✅ | — |
| **Bus d'événements entrant** | Déclencher des exécutions à partir de messages d'un bus | 🔨 | T5.9 |
| **Serveur MCP** | Exposer agents et workflows comme outils à d'autres agents/applications | 🔨 | T5.10 |
| **Ligne de commande** | Exploitation, scripts, intégration continue | 🔨 | T5.13 |
| **SDK Python / TypeScript** | Intégration par programme | 🔨 | T5.14 |
| Endpoint compatible OpenAI | Interopérabilité avec des outils clients courants | 🔨 (optionnel, évalué) | T5.15 |

### 1.2 Sortantes (la couche A agit ou informe)

| Interface | Usage | État | Tâche |
|---|---|---|---|
| Outils natifs | Fichiers, web, mémoire, HTTP | ✅ | T4.7, T4.8 |
| **Client MCP (stdio)** | Outils fournis par des processus locaux | ⚠️ | T5.11 |
| **Client MCP (HTTP)** | Outils fournis par des services distants (connecteurs) | 🔨 | T5.11 |
| **Import d'outils OpenAPI** | Transformer l'API d'un service en outils | 🔨 | T5.12 |
| **Webhooks sortants signés** | Notifier des systèmes (fin d'exécution, approbation demandée) | 🔨 | T5.7 |
| **Bus d'événements sortant** | Publier les événements sur un bus | 🔨 | T5.9 |
| Notifications Slack / Discord | Alertes simples | ⚠️ (variables d'environnement présentes) | — |
| Modèles de langage | Appels aux fournisseurs ou aux modèles locaux | ✅ | T7.3 |

---

## 2. API publique `/v1` (« Agent Gateway API »)

L'API interne `/api` reste telle quelle pour l'interface web. La nouvelle API `/v1` est **stable, versionnée, authentifiée et décrite par OpenAPI**. L'interface web migrera ensuite vers elle (T9.1).

### 2.1 Conventions

- **Authentification :** en-tête `Authorization: Bearer <jeton>` (jeton de service ou jeton OIDC).
- **Erreurs :** format `application/problem+json` (RFC 9457) : `type`, `title`, `status`, `detail`, `instance`, plus un champ `code` stable.
- **Idempotence :** en-tête `Idempotency-Key` accepté sur toutes les créations. Même clé et même contenu : même réponse. Même clé et contenu différent : erreur `409`.
- **Pagination :** curseur opaque (`?cursor=…&limit=…`).
- **Corrélation :** en-tête `traceparent` (W3C Trace Context) accepté et propagé ; la réponse renvoie `X-Request-Id`.
- **Versionnement :** `/v1` est stable ; les ajouts compatibles sont permis, les ruptures exigent `/v2`. Une dépréciation est annoncée au moins une version mineure à l'avance (en-tête `Deprecation`).

### 2.2 Ressources

| Méthode et chemin | Rôle |
|---|---|
| `POST /v1/runs` | Lance une exécution (asynchrone). Corps : cible (`agent` ou `workflow`), entrée, `thread_id` optionnel, options (`dry_run`, `deadline_seconds`, budgets), métadonnées. Réponse `202` + identifiant. |
| `GET /v1/runs/{id}` | État, entrée, résultat, usage (jetons, coût), erreurs |
| `GET /v1/runs` | Liste filtrable (état, agent, période, acteur) |
| `GET /v1/runs/{id}/events` | Flux SSE des événements ; reprise avec `Last-Event-ID` ; variante sans flux avec `?after=` |
| `POST /v1/runs/{id}/cancel` | Demande d'annulation |
| `GET /v1/approvals` | Approbations en attente (filtres) |
| `POST /v1/approvals/{id}` | Décision : `approve`, `reject` ou `edit` (arguments modifiés) |
| `GET/PUT/DELETE /v1/agents/{name}` | Définition d'agent (voir §6 des définitions en code) |
| `POST /v1/agents:import`, `GET /v1/agents:export` | Import / export de définitions versionnées |
| `GET/PUT /v1/workflows/{name}` | Définition de workflow |
| `GET /v1/tools` | Outils disponibles (natifs, MCP, OpenAPI, connecteurs) avec classe de risque |
| `GET/POST /v1/connectors`, `GET /v1/connectors/{id}/health` | Registre des connecteurs |
| `GET/POST/DELETE /v1/webhook-subscriptions` | Abonnements aux événements sortants |
| `GET /v1/webhook-deliveries` | Journal des livraisons et rejeu |
| `GET/POST/DELETE /v1/tokens` | Jetons de service (portées, expiration, rotation) |
| `GET /v1/version` | Version, commit, schéma de base |
| `GET /healthz`, `GET /readyz`, `GET /metrics` | Vivant, prêt, métriques (sans authentification, ou réseau restreint) |

### 2.3 Portées techniques (autorisation de base fournie par défaut)

`runs:create`, `runs:read`, `runs:cancel`, `approvals:read`, `approvals:resolve`, `agents:read`, `agents:write`, `workflows:read`, `workflows:write`, `connectors:read`, `connectors:write`, `webhooks:manage`, `tokens:manage`, `admin`.

Ces portées sont **techniques**. Les règles métier (« tel service ne peut agir que sur tel établissement ») relèvent de la couche C via `AuthorizationPort`.

---

## 3. Événements

### 3.1 Enveloppe
Format **CloudEvents** (JSON) :

```json
{
  "specversion": "1.0",
  "id": "evt_01J...",
  "source": "egen-agent-studio",
  "type": "egen.agent.run.succeeded",
  "time": "2026-12-18T10:15:30Z",
  "subject": "runs/run_01J...",
  "datacontenttype": "application/json",
  "traceparent": "00-...",
  "data": { "run_id": "run_01J...", "actor_id": "...", "scope_ref": "...", "...": "..." }
}
```

### 3.2 Catalogue initial (versionné, figé en T5.8)

`egen.agent.run.queued`, `…run.started`, `…run.waiting_approval`, `…run.succeeded`, `…run.failed`, `…run.cancelled`, `…run.timed_out`, `egen.agent.approval.requested`, `…approval.resolved`, `…approval.expired`, `egen.agent.tool.started`, `…tool.completed`, `…tool.failed`, `egen.agent.message.delta` (flux seulement), `egen.agent.budget.exceeded`, `egen.agent.connector.health_changed`.

### 3.3 Livraison fiable : le schéma « outbox »
1. Le changement d'état et l'événement sont écrits **dans la même transaction** (table `egen_outbox`).
2. Le rôle `delivery` lit l'outbox et envoie.
3. Succès : marqué livré. Échec : nouvelle tentative avec attente croissante ; après N échecs, mise en file « lettres mortes » consultable et rejouable.
4. Garantie : **au moins une fois**. Les destinataires dédupliquent par `id`.

### 3.4 Webhooks sortants signés
En-têtes :
```
X-Egen-Event-Id:   evt_01J...
X-Egen-Timestamp:  1766053000
X-Egen-Signature:  v1=<HMAC-SHA256(secret, timestamp + "." + corps)>
```
Le destinataire rejette si l'horodatage s'écarte de plus de 5 minutes (anti-rejeu) et compare la signature à temps constant. Chaque abonnement a son propre secret, rotatif.

### 3.5 Flux SSE
Chaque événement du flux porte un `id` croissant. Après une coupure, le client renvoie `Last-Event-ID` et reçoit les événements manqués (conservés en base pendant la durée de rétention). Un battement (`:keepalive`) est envoyé périodiquement.

---

## 4. MCP (Model Context Protocol)

### 4.1 Client MCP (la couche A appelle des outils externes)
- **Existant :** serveurs lancés comme processus locaux (stdio). À réserver au développement.
- **À construire :** transport HTTP (flux HTTP en continu), authentification par en-tête, TLS, délais, découverte rafraîchie, indicateur de santé. C'est le canal **recommandé** pour les connecteurs en production.

### 4.2 Serveur MCP (d'autres appellent la couche A)
Expose chaque agent et workflow autorisé comme un outil MCP (nom, description, schéma d'entrée) avec authentification. Permet à une application ou un agent tiers d'utiliser les agents EGEN comme des outils.

---

## 5. Import d'outils depuis OpenAPI

Un service décrit par OpenAPI devient un ensemble d'outils. Règles par défaut de classe de risque, **modifiables** dans le manifeste :

| Méthode HTTP | Classe de risque par défaut |
|---|---|
| `GET`, `HEAD` | `read` |
| `POST`, `PUT`, `PATCH` | `write` |
| `DELETE` | `destructive` |

---

## 6. Définitions d'agents « en code »

Un agent ou un workflow est décrit par un fichier versionné (YAML ou JSON) validé par un schéma. Cycle :

```
Git (source de vérité) ──► egen-agent agents plan   (affiche la différence, ne change rien)
                      └──► egen-agent agents apply  (applique, idempotent)
                      └──► egen-agent agents export (extrait l'état actuel vers des fichiers)
```

Le schéma exact est défini en T7.2. Il couvre : nom, description, modèle, consignes, outils autorisés, sous-agents, middlewares, budgets, règles d'approbation, mémoire, connaissance.

---

## 7. Contrat de connecteur (pour la couche B)

C'est la règle que tout connecteur doit respecter pour être branché sans modification de la couche A. Spécification complète en T6.1 ; voici le contenu arrêté.

### 7.1 Manifeste (décrit le connecteur)

```yaml
connector:
  id: "annuaire"                       # identifiant stable
  version: "1.2.0"                     # SemVer
  description: "Accès à l'annuaire des collaborateurs"
  endpoint: "https://annuaire.interne/mcp"   # point d'appel (MCP HTTP) 
  auth: { mode: "bearer", secret_ref: "annuaire_token" }   # référence, jamais la valeur
  health: "https://annuaire.interne/health"
tools:
  - name: "annuaire.rechercher_personne"
    description: "Recherche une personne par nom"
    input_schema: { ... JSON Schema ... }
    output_schema: { ... JSON Schema ... }
    risk: "read"                       # read | write | destructive
    idempotent: true                   # peut être rejoué sans effet supplémentaire
    supports_dry_run: false
    timeout_seconds: 10
    rate_limit: { per_minute: 60 }
```

### 7.2 Enveloppe d'un appel d'outil (ce que le connecteur reçoit)

| En-tête | Sens |
|---|---|
| `traceparent` | Corrélation distribuée |
| `Idempotency-Key` | Clé unique par tentative logique ; le connecteur doit dédupliquer |
| `X-Egen-Run-Id` | Identifiant de l'exécution |
| `X-Egen-Actor` / `X-Egen-Scope` | `actor_id` et `scope_ref` (opaques) |
| `X-Egen-Dry-Run` | `true` : ne rien modifier, décrire l'effet |
| `X-Egen-Deadline` | Heure limite absolue ; le connecteur abandonne après |

### 7.3 Réponse normalisée

```json
{ "status": "ok", "data": { ... } }
{ "status": "error",
  "error": { "code": "not_found", "message": "…", "category": "client|server|conflict|rate_limited|unavailable",
             "retryable": false } }
```

### 7.4 Règles imposées au connecteur
- Respecter l'idempotence annoncée. Un outil `idempotent: false` n'est **jamais** rejoué automatiquement.
- Honorer l'échéance et le mode simulation, ou ne pas l'annoncer.
- Ne jamais renvoyer de secret dans les résultats.
- Exposer un point de santé.
- Journaliser avec l'identifiant de trace reçu.

### 7.5 Ce que la couche A fait de chaque classe de risque
| Classe | Comportement par défaut (modifiable par `AuthorizationPort`) |
|---|---|
| `read` | Autorisé |
| `write` | Autorisé si la portée l'autorise ; approbation exigée selon réglage |
| `destructive` | Approbation **exigée** |

### 7.6 Résilience côté couche A (par connecteur)
Délais maximaux, relances uniquement pour les erreurs `retryable` d'outils idempotents, attente croissante avec dispersion, disjoncteur (arrêt temporaire après échecs répétés), limite de concurrence (cloison). Voir T6.4.

### 7.7 Kit de conformité
`egen-agent connector verify <manifeste ou URL>` exécute une série de tests contre un connecteur : santé, schémas, idempotence, simulation, échéance, erreurs normalisées. Un connecteur ne passe en production que s'il réussit (T6.6).

---

## 8. Ligne de commande et SDK (cible)

```
egen-agent run       lancer une exécution et suivre le flux
egen-agent status    état d'une exécution
egen-agent logs      événements d'une exécution
egen-agent approve   lister / décider les approbations
egen-agent agents    plan | apply | export | list
egen-agent tokens    créer | révoquer | faire tourner
egen-agent connector verify | list | health
egen-agent migrate   appliquer les migrations
egen-agent health    vérifier la plateforme
```

Les SDK Python et TypeScript sont générés à partir de la spécification OpenAPI et complétés d'exemples (T5.14).
