# Code mort retiré (T1.11)

| | |
|---|---|
| **Date** | 21 décembre 2026 |
| **Base** | Audit T1.9 ([audit/experimental.md](../audit/experimental.md)) ; outil `scripts/egen/find_dead_code.py` |
| **Commits** | Trois, par zone : backend (`b3272b6`), frontend et Tauri, MCP et dépendances (voir l'historique de la branche) |

## 1. Résultat

| Zone | Avant | Retiré | Après |
|---|---|---|---|
| Backend : modules Python | 263 | **31 fichiers**, 14 084 lignes brutes (environ 11 600 lignes de code) | 232 ; 5 inatteignables conservés volontairement |
| Frontend : fichiers TypeScript | 230 | **28 fichiers** inatteignables, page Community, 7 966 lignes brutes retirées de `src/` | 200 ; 3 inatteignables conservés (réemploi en T9.3) |
| Coque bureau Tauri | 9 fichiers (`src-tauri/`) | tout | 0 |
| Dépendances JavaScript | — | `@tanstack/react-query`, 3 paquets `@tauri-apps/*`, `@tauri-apps/cli` (8 paquets en tout, avec leurs dépendances) | — |
| Dépendances Python | — | `fastapi-mcp` | — |
| Définitions de serveurs MCP intégrés | 19 | 6 inutilisables (`git`, `web`, `code_execution`, `time`, `test_runner`, `static_analyzer`) | 13 |

## 2. Conservé volontairement
- `services/audit_service.py` : base de T4.10.
- `core.middleware.dynamic_tools`, `core.tools.bigtool_registry`, `models.agent_config_schema`, `services.deepagents_middleware` : cités par des tests.
- `features/workflows/ui/HITLApproval.tsx`, `features/workflows/execution/ExecutionEventLog.tsx`, `features/workflows/execution/WorkflowRunHistory.tsx` : à réemployer pour les écrans d'exploitation (T9.3).

## 3. Vérifications faites
- Backend : `import main` fonctionne, **295 routes** (inchangé : les routes retirées n'étaient pas montées), 731 tests réussis, `ruff` réussi.
- Frontend : lint, formatage, types, construction, 8 tests navigateur Hermes, `npm audit` (0 vulnérabilité).
- Dépendances : verrouillage Python synchronisé (`check_lock.sh`), `npm install` régénéré.
- Test de fumée de la base de référence (agent, chat en flux, workflow à deux agents) : **réussi** après tous les retraits (le constat connu F4 sur l'endpoint sans flux est inchangé).

## 4. Enseignements
- **Un import non relatif échappe à l'outil de détection** : deux sélecteurs de dossier utilisaient `@tauri-apps/plugin-dialog` par un `import()` dynamique. C'est la vérification de types (`tsc`) qui l'a révélé après le retrait des paquets. Règle : après tout retrait de dépendance, relancer **tous** les contrôles, pas seulement la détection de code mort.
- Une première tentative de retrait des définitions MCP a emporté 18 entrées au lieu de 3 (découpage trop large) ; détecté par le contrôle du résultat, annulé et refait par une coupure ligne à ligne. Règle : vérifier la liste des clés restantes après chaque coupure.
