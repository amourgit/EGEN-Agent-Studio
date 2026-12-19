# Audit du frontend (T1.2)

| | |
|---|---|
| **Date** | 19 décembre 2026 |
| **Base examinée** | `eb786cf` ; le dossier `src/egen/` (ajouts du fork) est exclu des mesures |
| **Méthode** | Inventaire **généré** (`scripts/egen/inventory_frontend.py`) + lecture de `App.tsx`, `lib/api-client.ts`, `config/api.ts` et des points de communication réseau |
| **Fichiers générés** | [frontend-inventaire.md](frontend-inventaire.md) · colonne `zones_interface` de [routes.csv](routes.csv) |

## 1. Chiffres clés

| Mesure | Valeur |
|---|---|
| Fichiers TypeScript / TSX | 231 (hors `src/egen/`) |
| Lignes de code | 70 558 (dont **36 269**, soit 51 %, dans `features/workflows`) |
| Routes du backend appelées par au moins un écran | **124 chemins sur 238** (162 couples méthode-chemin sur 295) |
| Méthodes du client d'API central (`lib/api-client.ts`) | 157 rattachées à une route |
| Tests automatisés de l'interface | 1 fichier : 8 tests navigateur de l'assistant Hermes |
| Internationalisation | **Aucune** (textes en anglais écrits dans les composants) |

## 2. Structure applicative

Technologies constatées : React 19, TypeScript, Tailwind 4, Vite 7, React Flow 11 (éditeur de graphes), Three.js (vue 3D), Zustand (3 magasins dans la vue spatiale), axios, `react-markdown` + KaTeX, Tauri (coque bureau).

**Navigation.** `App.tsx` utilise `HashRouter` mais **n'a pas de routes** : l'écran affiché est une variable d'état `View` à 10 valeurs, chacune chargée à la demande :

| Vue (`View`) | Composant | Zone de code |
|---|---|---|
| `studio` | `WorkflowCanvas` (éditeur de workflows) | `features/workflows/canvas` |
| `spatial` | `SpatialWorkflowView` (vue 3D) | `features/workflows/spatial` |
| `library` | `WorkflowLibraryView` | `features/workflows/library` |
| `agents` | `ModernAgentLibrary`, `AgentLoadouts` | `features/agents` |
| `skills` | `SkillLibrary` | `features/skills` |
| `knowledge` | `KnowledgeView` | `features/knowledge` |
| `hermes` | `HermesWorkspace` | `features/hermes` |
| `settings` | `SettingsPage` | `pages`, `features/settings` |
| `home`, `community` | `HomePage`, `CommunityPage` | `pages` |
| (transversal) | `GlobalChatModal` | `features/chat` |

Conséquence : **l'adresse du navigateur ne reflète pas l'écran** (pas de liens profonds, pas de signets). Pour les écrans d'exploitation du fork (`src/egen/`), on utilisera la règle « seulement un `#nom` simple » et on les branchera dans ce sélecteur de vues avec une modification minimale de `App.tsx` (à noter dans `modifications-amont.md`).

**État.** Contextes React (`ChatContext`, `ProjectContext`, `DownloadContext`, notifications), Zustand dans la seule vue 3D, `localStorage` pour des préférences d'interface (`langconfig-theme`, `langconfig-workflow`, `langconfig-current-task-id`, `activeProjectId`, coûts affichés par workflow, agents récents) : **aucun secret n'est stocké dans le navigateur**. `@tanstack/react-query` est dans `package.json` mais **n'est utilisé nulle part** (aucun `QueryClient`) : dépendance inutile.

## 3. Communication avec l'API

| Style | Fichiers | Remarque |
|---|---:|---|
| `apiClient` (axios, `lib/api-client.ts`, 157 méthodes) | 67 | Point central ; intercepteur de réponse (conflits 409, limite de débit 429, notifications) ; **aucun intercepteur ajoutant un en-tête d'authentification** |
| `fetch` direct | 14 | Contourne le client central (Google OAuth, tests d'agents, flux de chat, bibliothèque de fichiers, profils PII, présentations, versions de fichiers…) |
| `EventSource` | 2 | `hooks/useWorkflowStream.ts` (flux d'exécution) et `features/hermes/ui/HermesWorkspace.tsx` (flux Codex) |
| Flux lu à la main (`getReader()`) | 2 | `features/chat/hooks/useChatStreaming.ts`, `components/common/AgentChatTester.tsx` |

Adresse de l'API : `config/api.ts` : **vide en développement** (proxy de Vite), **`http://localhost:8780` par défaut en production** sauf si `VITE_API_BASE_URL` est défini **à la compilation**.

## 4. Constats

| # | Constat | Conséquence | Tâche |
|---|---|---|---|
| F-1 | L'adresse de l'API est fixée **à la compilation** (`VITE_API_BASE_URL`, défaut `localhost:8780`) | Une image unique ne peut pas viser deux environnements | T2.3 (adresse injectée à l'exécution) |
| F-2 | Aucune injection d'authentification ; 14 fichiers appellent `fetch` en contournant le client | Pour ajouter un jeton à **tous** les appels, il faut un point unique : migrer les `fetch` vers une fonction commune ou le client | T9.1 |
| F-3 | **`EventSource` ne peut pas envoyer d'en-tête `Authorization`** (limite du navigateur). Les deux flux concernés cesseraient de fonctionner dès que l'API exige un jeton. | Remplacer par un flux `fetch` avec en-tête (c'est déjà la méthode de `useChatStreaming`). On ne place **pas** de jeton dans l'URL (les adresses finissent dans les journaux). | T9.1, ADR-023 |
| F-4 | Pas de routes d'URL : 10 écrans pilotés par un état | Pas de lien profond vers un écran ; l'intégration d'écrans d'exploitation passe par le sélecteur de vues | T9.3 |
| F-5 | Aucune internationalisation | Le français par défaut exige l'extraction de tous les textes visibles | T9.7 |
| F-6 | `@tanstack/react-query` inutilisé | Dépendance morte (surface d'attaque et temps d'installation) | T9.8 |
| F-7 | `features/workflows` pèse 36 269 lignes (51 % du frontend) et contient l'éditeur, la bibliothèque, la vue 3D, les panneaux de configuration | Zone à ne pas modifier en profondeur : le fork ajoute ses écrans à côté | ADR-002 |
| F-8 | Fonctions expérimentales dans l'interface : vue 3D (`spatial`), page « Community », assistant Hermes et Codex, présentations, bouton Google OAuth ; coque Tauri (`lib/tauri-backend.ts`) | À désactiver par option en production | ADR-011, T9.8 |
| F-9 | Bundles lourds mais chargés à la demande : `vendor-3d` 955 Ko, `vendor-export` 866 Ko, `prism` 622 Ko, `WorkflowCanvas` 541 Ko (36 fichiers JavaScript au total) ; la construction vérifie que 3D et export restent différés | Acceptable pour une application d'administration ; budget de performance à fixer | T9.9 |
| F-10 | Un seul fichier de tests d'interface (Hermes) ; le reste est protégé par le typage strict et les contrôles Biome | Les écrans ajoutés par le fork doivent avoir leurs propres tests navigateur | T10.3 |
| F-11 | 133 couples méthode-chemin du backend ne sont appelés par aucun écran (voir `audit/backend.md`, R10) | À classer dans T1.9 | T1.9 |

## 5. Appels d'API par zone fonctionnelle

Résumé (détail et liste des chemins non appelés dans [frontend-inventaire.md](frontend-inventaire.md)) :

| Zone | Modules backend appelés (chemins distincts) |
|---|---|
| `features/workflows` | `workspace` (19), `workflows` (12), `triggers` (7), `schedules` (6), `orchestration` (4), `chat` (3), `deepagents` (3), `knowledge.store` (3), `settings` (2), `tasks` (2), autres |
| `features/agents` | `custom-tools` (7), `skills` (2), `deepagents` (2), `workflows` (1), `generation` (1) |
| `features/chat` | `chat` (10), `deepagents` (1) |
| `features/tools` | `custom-tools` (8) |
| `features/knowledge` | `rag` (6), `repositories` (4) |
| `features/hermes` | `hermes` (5), `codex` (4), `platform-brain` (3) |
| `features/settings` | `model servers` (4), `local models` (3) |
| `features/memory` | `knowledge.store` (2), `workflows` (2) |
| `features/skills` | `skills` (4) |
| `pages` | `settings` (6), `projects` (1) |
| `hooks` | `background-tasks` (4), `settings` (2) |

## 6. Ce que cet audit change dans le plan
- **ADR-023** : flux d'événements avec en-tête d'authentification, sans `EventSource` (T9.1, T4.3).
- T9.1 : ajouter explicitement la migration des 14 usages de `fetch` et des 2 `EventSource`.
- T9.8 : ajouter le retrait de `@tanstack/react-query`.
- T9.3 : intégration des écrans du fork dans le sélecteur de vues.

## 7. Limites de cet audit
- Rattachement des appels par recherche de chaînes (chemins entre guillemets) et d'appels de méthodes du client : un chemin construit dynamiquement n'est pas repéré.
- L'interface n'a pas été parcourue manuellement dans un navigateur pour cet audit (hors tests Hermes) ; la qualité visuelle et l'ergonomie ne sont pas évaluées.
