# Audit du code expérimental et du code mort (T1.9)

| | |
|---|---|
| **Date** | 21 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Outil `scripts/egen/find_dead_code.py` (graphe d'importations à partir de `main` côté backend et de `src/main.tsx` côté frontend, scripts d'installation comptés comme points d'entrée) ; mesure de taille des zones expérimentales ; recoupement avec les audits T1.1 à T1.8 |
| **Résultat brut** | [code-mort.md](code-mort.md) (généré) |
| **Décisions** | Trois valeurs : **conserver**, **fermer par défaut** (le code reste, désactivé par configuration), **supprimer** (retiré par la tâche T1.11). Cadre : ADR-011 de [06-DECISIONS-ARCHITECTURE.md](../06-DECISIONS-ARCHITECTURE.md). |

## 1. Chiffres

| Zone | Atteignable | Inatteignable | Dont sans aucun test |
|---|---:|---:|---:|
| Backend (263 modules Python) | 227 | **36** | 32 modules, **11 739 lignes** |
| Frontend (230 fichiers TypeScript) | 198 | **32** | **8 011 lignes** (aucun test d'interface pour eux) |

Soit environ **19 750 lignes** (13 % du code applicatif) qui ne servent à rien dans l'application, et qui augmentent la surface d'attaque et le coût de lecture.

**Limite de la méthode :** « inatteignable » signifie qu'aucun chemin d'importation n'y mène depuis le point d'entrée. Un chargement par nom construit à l'exécution ne serait pas vu (aucun repéré). Les 4 scripts d'installation lancés par chemin de fichier (`db/init_*`, `db/seed_*`, `db/add_*`) sont comptés comme points d'entrée, pas comme code mort.

## 2. Code mort du backend

### 2.1 À supprimer (T1.11) : 11 739 lignes, aucun test ne les cite

| Module | Lignes | Nature |
|---|---:|---|
| `core.codegen.workflow_exporter_old` | 2 494 | Ancien exportateur remplacé par `workflow_exporter` |
| `schemas.workflow_config`, `workflow_blueprint`, `workflow_state`, `directive`, `mcp_content` | 1 727 | Schémas jamais importés |
| `core.workflows.runner` | 519 | Fonction `execute_workflow` documentée mais jamais appelée (l'exécution réelle est dans `api/workflows/execution.py`) |
| `core.agents.delegation` | 501 | Délégation par capacités (confirmé mort en T1.3) |
| `core.middleware.advanced`, `core.middleware.presets` | 955 | Middlewares jamais câblés (T1.7) |
| `core.workflows.swarm`, `core.workflows.supervisor`, `core.workflows.graph` | 1 272 | Superviseur et essaim maison, graphe orchestrateur (T1.3) |
| `core.http.adapter`, `core.http.bridge` | 796 | Passerelle HTTP jamais utilisée |
| `core.agents.specialized.{sql_agent, pandas_agent, json_agent}` | 805 | Agents spécialisés jamais utilisés (le premier exécute du SQL : bonne raison de les retirer) |
| `core.context.{compactor, content_blocks, runtime}` | 888 | Jamais importés |
| `core.utils.{trustcall, dynamic_prompts}` | 712 | Jamais importés |
| `api.mcp.config` | 396 | Routeur non monté, importe un module inexistant (T1.1) |
| `services.deepagents_instrumentation` | 202 | Jamais importé |
| `core.templates.general_purpose`, `orchestration.*` | 112 | Jamais importés |

### 2.2 À **conserver** malgré tout
| Module | Raison |
|---|---|
| `services.audit_service` (352 lignes) | Jamais appelé, mais c'est la base de **T4.10** (journal d'audit) : on l'utilise au lieu de le réécrire |
| 4 modules cités par des tests (`core.middleware.dynamic_tools`, `core.tools.bigtool_registry`, `models.agent_config_schema`, `services.deepagents_middleware`, 497 lignes) | Retirer le code oblige à retirer ses tests ; gain trop faible : à réexaminer en P7 |
| 4 scripts d'installation `db/init_*`, `db/seed_*`, `db/add_project_id_column` | Lancés par `setup.py` et documentés |

*(`api/schemas.py`, fichier masqué par le paquet `api/schemas/`, n'apparaît pas dans le graphe de modules ; il est à supprimer aussi, voir T1.1 R12.)*

## 3. Code mort du frontend

32 fichiers, 8 011 lignes, jamais importés depuis `main.tsx`. Les plus gros :

| Fichier | Lignes |
|---|---:|
| `features/workflows/canvas/dialogs/WorkflowSettingsDialog.tsx` | 679 |
| `features/tools/ui/ToolLibrary.tsx` | 575 |
| `components/common/AgentChatTester.tsx` | 517 |
| `components/common/FormattedOutputViewer.tsx` | 447 |
| `features/workflows/ui/ExportDialog.tsx` | 421 |
| `features/memory/ui/MemoryView.tsx` | 410 |
| `features/workflows/canvas/hooks/useWorkflowExecution.ts` | 367 |

**Décision :** supprimer, **sauf** trois composants à **réemployer** pour les écrans d'exploitation du fork (T9.3) : `features/workflows/ui/HITLApproval.tsx` (interface d'approbation humaine, 242 lignes), `features/workflows/execution/ExecutionEventLog.tsx` (journal d'événements, 301) et `features/workflows/execution/WorkflowRunHistory.tsx` (historique d'exécutions, 288). La suppression est vérifiée par `npm run build` et `npm run check:interfaces`.

## 4. Fonctions expérimentales : décisions

| Élément | Taille | État constaté | Décision | Tâche |
|---|---|---|---|---|
| **Coque Tauri** (`src-tauri/`, `lib/tauri-backend.ts`, 3 paquets `@tauri-apps/*` + CLI) | 121 lignes Rust, 69 TypeScript | Non branchée à l'interface web ; `tauri-backend.ts` inatteignable ; le produit est une plateforme serveur | **Supprimer** (y compris dépendances et script `tauri`) | T1.11, T9.8 |
| **Harnais Codex** (`services/codex_harness.py`, `api/codex`) | 691 lignes | Fermé par défaut (`ENABLE_EXPERIMENTAL_LOCAL_APIS` faux, appelant en boucle locale, approbation forcée) | **Fermer par défaut** ; hors périmètre de la 1.0 ; réévaluer en P7 | T4.8, T7.x |
| **Hermes** (assistant de brouillons validés par approbation) | 548 + 138 + 642 lignes, 8 tests navigateur | Fermé par défaut ; **limité à la boucle locale**, donc **inutilisable derrière un proxy** | **Conserver, fermé par défaut** ; son modèle « brouillon puis approbation » est le bon patron pour un agent qui configure d'autres agents ; à rouvrir derrière l'authentification en P7 | T7.x, T4.3 |
| **Cerveau de plateforme** (`platform_brain_service`) | 515 + 47 lignes | Recherche lexicale en mémoire ; utilisé par Hermes | Suit Hermes | T7.x |
| **Présentations** (génération de diapositives, `presentation_service`, `api/presentations`, `presentation_jobs`) et **OAuth Google** (`oauth_service`, `api/auth/google`) | 771 + 323 + 294 + 202 lignes ; 12 routes sans aucun appel par l'interface | Hors périmètre de la couche agent ; Google OAuth = surface d'attaque supplémentaire | **Fermer par défaut** puis **supprimer** si aucun besoin n'est exprimé avant T9.8 | T9.8 |
| **Vue 3D** (`features/workflows/spatial`, Three.js) | 4 838 lignes ; bundle 955 Ko chargé à la demande | Fonctionnelle mais sans rapport avec l'exploitation | **Fermer par défaut** (masquer la vue) ; code conservé pour limiter la divergence avec l'amont | T9.8 |
| **Page « Community »** | 87 lignes | Maquette | **Supprimer** | T1.11 |
| **Mémoire (écrans `MemoryView`, `MemoryManager`)** | 694 lignes | Inatteignables | **Supprimer** | T1.11 |
| **Dépendances inutiles** : `@tanstack/react-query` (jamais utilisée), `fastapi-mcp` (jamais importée) | — | Mortes | **Supprimer** des fichiers d'exigences et régénérer les verrouillages | T1.11 |
| **Serveurs MCP intégrés** `git`, `web`, `code_execution` | — | Paquets inexistants (T1.5) | **Supprimer** les définitions | T1.11 |
| **Outils factices** `memory_store`, `memory_recall` | — | Ne stockent rien (T1.5) | **Retirer des modèles d'agents** ; brancher ou supprimer en T7.4 | T7.4 |

## 5. Ce que cet audit change dans le plan
- **Nouvelle tâche T1.11** : retirer le code mort identifié (§2.1, §3, dépendances inutiles), avec vérification par toute la suite de contrôles, avant de bâtir dessus.
- ADR-011 précisé (voir [06-DECISIONS-ARCHITECTURE.md](../06-DECISIONS-ARCHITECTURE.md)).
- T9.8 réduit : ne reste que le traitement des présentations, d'OAuth Google et de la vue 3D.

## 6. Reproduire
```
python scripts/egen/find_dead_code.py --backend
python scripts/egen/find_dead_code.py --frontend
```
