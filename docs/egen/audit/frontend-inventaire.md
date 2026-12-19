# Inventaire du frontend (généré)

Fichier généré par `scripts/egen/inventory_frontend.py` ; ne pas modifier à la main.

## Zones du code (`src/`, hors `src/egen/`) : 231 fichiers, 70558 lignes de code

| Zone | Fichiers | Lignes de code | Chemins d'API repérés | Styles de communication (fichiers) |
|---|---:|---:|---:|---|
| `features/workflows` | 117 | 36269 | 66 | apiClient (axios) : 29, fetch direct : 7 |
| `features/agents` | 7 | 8325 | 13 | apiClient (axios) : 5 |
| `features/chat` | 16 | 2881 | 11 | apiClient (axios) : 7, fetch direct : 1, flux lu à la main : 1 |
| `features/tools` | 4 | 2760 | 8 | apiClient (axios) : 4 |
| `features/knowledge` | 8 | 2374 | 10 | apiClient (axios) : 5 |
| `components/common` | 13 | 2353 | 4 | apiClient (axios) : 1, fetch direct : 1, flux lu à la main : 1 |
| `hooks` | 8 | 2189 | 6 | EventSource : 1, apiClient (axios) : 3, fetch direct : 2 |
| `features/settings` | 7 | 2153 | 7 | apiClient (axios) : 2, fetch direct : 1 |
| `components/ui` | 15 | 1870 | 1 | apiClient (axios) : 1 |
| `lib` | 5 | 1864 | 0 | fetch direct : 1 |
| `pages` | 4 | 1744 | 7 | apiClient (axios) : 3 |
| `types` | 7 | 1269 | 0 | — |
| `utils` | 4 | 998 | 0 | — |
| `features/memory` | 2 | 694 | 4 | apiClient (axios) : 2 |
| `features/skills` | 4 | 679 | 4 | apiClient (axios) : 1 |
| `features/hermes` | 1 | 642 | 12 | EventSource : 1, apiClient (axios) : 1 |
| `(racine)` | 3 | 499 | 2 | apiClient (axios) : 1 |
| `components/workflows` | 1 | 290 | 2 | apiClient (axios) : 1 |
| `components/layout` | 1 | 282 | 0 | — |
| `components/auth` | 1 | 192 | 0 | fetch direct : 1 |
| `contexts` | 2 | 148 | 1 | apiClient (axios) : 1 |
| `config` | 1 | 83 | 0 | fetch direct : 1 |

Le client central `lib/api-client.ts` définit 157 méthodes rattachées à au moins une route.

## Appels d'API par zone (modules backend touchés, nombre de chemins distincts)

- **`features/workflows`** : `api.workspace.routes` (19), `api.workflows.routes` (12), `api.triggers.routes` (7), `api.schedules.routes` (6), `api.workflows.execution` (4), `api.agents.deep_agents` (3), `api.chat.routes` (3), `api.knowledge.store` (3), `api.system.settings` (2), `api.tasks.routes` (2), `api.system.debug` (1), `api.knowledge.rag` (1), `api.projects.routes` (1), `api.skills.routes` (1), `api.tools.routes` (1)
- **`features/agents`** : `api.tools.routes` (7), `api.skills.routes` (2), `api.agents.deep_agents` (2), `api.workflows.routes` (1), `api.agents.generator` (1)
- **`features/chat`** : `api.chat.routes` (10), `api.agents.deep_agents` (1)
- **`features/tools`** : `api.tools.routes` (8)
- **`features/knowledge`** : `api.knowledge.rag` (6), `api.repositories.routes` (4)
- **`components/common`** : `api.chat.routes` (4)
- **`hooks`** : `api.system.background_tasks` (4), `api.system.settings` (2)
- **`features/settings`** : `api.models.servers` (4), `api.models.local` (3)
- **`components/ui`** : `api.knowledge.rag` (1)
- **`pages`** : `api.system.settings` (6), `api.projects.routes` (1)
- **`features/memory`** : `api.knowledge.store` (2), `api.workflows.routes` (2)
- **`features/skills`** : `api.skills.routes` (4)
- **`features/hermes`** : `api.hermes.routes` (5), `api.codex.routes` (4), `api.platform_brain.routes` (3)
- **`(racine)`** : `api.workflows.routes` (2)
- **`components/workflows`** : `api.chat.routes` (2)
- **`contexts`** : `api.projects.routes` (1)

## Couverture

124 chemins sur 238 sont repérés dans le code de l'interface.

### Chemins non repérés

- `api.agents.deep_agents` : `/api/deepagents/exports/{export_id}/download`, `/api/deepagents/import`, `/api/deepagents/{agent_id}/exports`
- `api.agents.generator` : `/api/generation/health`
- `api.agents.routes` : `/api/agents/recipes`, `/api/agents/recipes/{recipe_id}`, `/api/agents/templates`, `/api/agents/templates/{template_id}`
- `api.audio.routes` : `/api/audio/transcribe`, `/api/audio/upload`
- `api.auth.google` : `/api/auth/google/authorize`, `/api/auth/google/callback`, `/api/auth/google/disconnect`, `/api/auth/google/refresh`, `/api/auth/google/status`
- `api.chat.routes` : `/api/chat/health`, `/api/chat/message`, `/api/chat/message/stream`, `/api/chat/{session_id}/approve`, `/api/chat/{session_id}/messages/{message_index}/bank`, `/api/chat/{session_id}/recover`, `/api/chat/{session_id}/recover/restore`
- `api.codex.routes` : `/api/codex/login/device`
- `api.hermes.routes` : `/api/hermes/tools`, `/api/hermes/validate/workflow`
- `api.hitl.routes` : `/api/hitl/tools/approve`, `/api/hitl/tools/pending`, `/api/hitl/{workflow_id}/approve`, `/api/hitl/{workflow_id}/reject`, `/api/hitl/{workflow_id}/status`
- `api.images.routes` : `/api/images/cleanup`, `/api/images/workflow/{workflow_id}/task/{task_id}`, `/api/images/workflow/{workflow_id}/task/{task_id}/export`, `/api/images/{image_id}`
- `api.knowledge.rag` : `/api/rag/index/{document_id}`
- `api.memory.routes` : `/api/memory/projects/{project_id}/memories`, `/api/memory/projects/{project_id}/memories/search`, `/api/memory/projects/{project_id}/memories/stats`, `/api/memory/projects/{project_id}/memories/{memory_id}`
- `api.models.capabilities` : `/api/models/{model_name}/capabilities`
- `api.models.local` : `/api/local-models/validate-config`
- `api.pii_profiles.routes` : `/api/pii-profiles`, `/api/pii-profiles/types/available`, `/api/pii-profiles/{profile_id}`, `/api/pii-profiles/{profile_id}/test`
- `api.presentations.routes` : `/api/presentations/`, `/api/presentations/formats`, `/api/presentations/generate`, `/api/presentations/{job_id}`, `/api/presentations/{job_id}/download`, `/api/presentations/{job_id}/status`
- `api.presets.actions` : `/api/action-presets/`, `/api/action-presets/categories/list`, `/api/action-presets/recommended/{agent_type}`, `/api/action-presets/{preset_id}`
- `api.projects.routes` : `/api/projects/{project_id}`, `/api/projects/{project_id}/index`
- `api.repositories.routes` : `/api/repositories/{repo_id}/file`, `/api/repositories/{repo_id}/files`
- `api.schemas.routes` : `/api/output-schemas`, `/api/output-schemas/{schema_name}`, `/api/output-schemas/{schema_name}/validate`
- `api.skills.routes` : `/api/skills/debug/init`, `/api/skills/debug/paths`, `/api/skills/debug/registry-state`, `/api/skills/debug/reload-verbose`, `/api/skills/match`, `/api/skills/{skill_id}/invoke`, `/api/skills/{skill_id}/record-execution`, `/api/skills/{skill_id}/reload`, `/api/skills/{skill_id}/stats`
- `api.system.background_tasks` : `/api/background-tasks/stats`
- `api.system.debug` : `/api/debug/emit-test-subagent-events/{workflow_id}`
- `api.system.health` : `/health/`, `/health/detailed`, `/health/metrics`
- `api.system.settings` : `/api/settings/api-keys/{provider}`, `/api/settings/available-models`, `/api/settings/default-guardrails`, `/api/settings/reset`
- `api.tasks.routes` : `/api/tasks/project/{project_id}/recent`, `/api/tasks/stats/summary`, `/api/tasks/{task_id}/events`
- `api.webhooks.routes` : `/api/webhooks/trigger/{trigger_id}`, `/api/webhooks/trigger/{trigger_id}/test`
- `api.workflows.checkpoints` : `/api/checkpoints/workflow/{workflow_id}`, `/api/checkpoints/workflow/{workflow_id}/latest`, `/api/checkpoints/{checkpoint_id}`, `/api/checkpoints/{checkpoint_id}/restore`
- `api.workflows.execution` : `/api/orchestration/health`, `/api/orchestration/tasks/{task_id}/events`, `/api/orchestration/tasks/{task_id}/files`, `/api/orchestration/tasks/{task_id}/files/{filename}`, `/api/orchestration/workflows/{workflow_id}/debug`, `/api/orchestration/workflows/{workflow_id}/events`, `/api/orchestration/workflows/{workflow_id}/stream`
- `api.workflows.routes` : `/api/workflows/import`, `/api/workflows/{workflow_id}/executions`, `/api/workflows/{workflow_id}/executions/cleanup`, `/api/workflows/{workflow_id}/export/config/preview`, `/api/workflows/{workflow_id}/template`
- `api.workspace.routes` : `/api/workspace/default/files`, `/api/workspace/default/files/{filename}`, `/api/workspace/default/files/{filename}/content`, `/api/workspace/default/files/{filename}/index`, `/api/workspace/files/bulk-delete`, `/api/workspace/tasks/{task_id}/files/{filename}`, `/api/workspace/tasks/{task_id}/files/{filename}/content`, `/api/workspace/tasks/{task_id}/files/{filename}/index`, `/api/workspace/workflows/{workflow_id}/files/grouped`
- `fastapi.applications` : `/docs`, `/docs/oauth2-redirect`, `/openapi.json`, `/redoc`
