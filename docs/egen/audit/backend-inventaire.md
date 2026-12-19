# Inventaire du backend (généré)

Fichier généré par `scripts/egen/inventory_backend.py` ; ne pas modifier à la main.

## Paquets

| Paquet | Fichiers | Lignes de code |
|---|---:|---:|
| `core` | 108 | 45474 |
| `api` | 69 | 16229 |
| `services` | 36 | 12863 |
| `models` | 24 | 3196 |
| `tools` | 5 | 2769 |
| `schemas` | 7 | 2561 |
| `db` | 7 | 614 |
| `(racine)` | 3 | 590 |
| `middleware` | 2 | 423 |
| `constants` | 2 | 34 |
| `orchestration` | 2 | 28 |
| `egen` | 1 | 10 |
| **Total (hors tests, migrations, scripts, exemples)** | **266** | **84791** |

## Modèles de base de données

36 tables déclarées dans `backend/models/`.

| Table | Classe | Colonnes | Fichier |
|---|---|---:|---|
| `agent_exports` | `AgentExport` | 11 | `deep_agent.py` |
| `audit_logs` | `AuditLog` | 17 | `audit_log.py` |
| `background_tasks` | `BackgroundTask` | 12 | `background_task.py` |
| `chat_sessions` | `ChatSession` | 19 | `deep_agent.py` |
| `context_documents` | `ContextDocument` | 16 | `core.py` |
| `custom_output_schemas` | `CustomOutputSchema` | 11 | `custom_schema.py` |
| `custom_tools` | `CustomTool` | 25 | `custom_tool.py` |
| `deep_agent_templates` | `DeepAgentTemplate` | 20 | `deep_agent.py` |
| `directives` | `Directive` | 6 | `core.py` |
| `execution_events` | `ExecutionEvent` | 8 | `execution_event.py` |
| `file_versions` | `FileVersion` | 17 | `file_version.py` |
| `git_repositories` | `GitRepository` | 13 | `git_repository.py` |
| `hermes_drafts` | `HermesDraft` | 13 | `hermes.py` |
| `local_models` | `LocalModel` | 20 | `local_model.py` |
| `oauth_tokens` | `OAuthToken` | 9 | `oauth_token.py` |
| `pii_profiles` | `PIIProfile` | 10 | `pii_profile.py` |
| `presentation_jobs` | `PresentationJob` | 13 | `presentation_job.py` |
| `projects` | `Project` | 12 | `core.py` |
| `scheduled_run_logs` | `ScheduledRunLog` | 10 | `workflow_schedule.py` |
| `search_history` | `SearchHistory` | 17 | `core.py` |
| `session_documents` | `SessionDocument` | 13 | `deep_agent.py` |
| `settings` | `Settings` | 39 | `settings.py` |
| `skill_executions` | `SkillExecution` | 13 | `skill.py` |
| `skills` | `Skill` | 22 | `skill.py` |
| `subagent_jobs` | `SubagentJob` | 10 | `subagent_job.py` |
| `tasks` | `Task` | 26 | `core.py` |
| `tool_execution_logs` | `ToolExecutionLog` | 15 | `custom_tool.py` |
| `trigger_logs` | `TriggerLog` | 10 | `workflow_trigger.py` |
| `workflow_evaluation_cases` | `WorkflowEvaluationCase` | 18 | `workflow.py` |
| `workflow_evaluations` | `WorkflowEvaluation` | 17 | `workflow.py` |
| `workflow_executions` | `WorkflowExecution` | 14 | `workflow.py` |
| `workflow_profiles` | `WorkflowProfile` | 22 | `workflow.py` |
| `workflow_schedules` | `WorkflowSchedule` | 15 | `workflow_schedule.py` |
| `workflow_triggers` | `WorkflowTrigger` | 11 | `workflow_trigger.py` |
| `workflow_versions` | `WorkflowVersion` | 10 | `workflow.py` |
| `workspace_files` | `WorkspaceFile` | 20 | `workspace_file.py` |

## Services

| Service | Lignes | Rôle (première ligne de la documentation du module) |
|---|---:|---|
| `agent_generator_service.py` | 165 | Simple AI-powered agent configuration generator for v1 alpha. |
| `audit_service.py` | 352 | Audit Logging Service |
| `chat_session_manager.py` | 204 | Chat Session Manager |
| `codex_harness.py` | 620 | Local Codex CLI harness for Hermes. |
| `context_document_indexer.py` | 604 | Context Document Indexing Service - Refactored with LangChain Community |
| `context_retrieval.py` | 681 | DNA-Augmented HyDE Context Retrieval Service |
| `context_window_manager.py` | 517 | Context Window Management Service |
| `conversation_context.py` | 426 | Conversation Context Service |
| `deepagent_factory.py` | 1181 | DeepAgent Factory Service. |
| `deepagents_instrumentation.py` | 202 | DeepAgents Instrumentation Middleware |
| `deepagents_middleware.py` | 28 | Compatibility exports for Deep Agents middleware. |
| `diff_service.py` | 329 | Diff Service - Generate diffs for file version comparison. |
| `encryption.py` | 83 | Encryption Service for Securing Sensitive Data |
| `event_bus.py` | 182 | In-memory event bus for desktop application. |
| `export_service.py` | 644 | Export Service for DeepAgents. |
| `file_storage.py` | 99 | File Storage Service |
| `git_repository_service.py` | 343 | Git Repository Service — Clone, sync, and browse git repos. |
| `hermes_service.py` | 548 | Hermes draft validation and approval-gated apply operations. |
| `image_storage.py` | 229 | Image Storage Service |
| `llama_config.py` | 187 | LlamaIndex Configuration Service |
| `local_model_service.py` | 290 | Local Model Service |
| `mcp_manager.py` | 617 | MCP Manager Service |
| `model_server_discovery.py` | 239 | Model server discovery for local/OpenAI-compatible LLM servers. |
| `oauth_service.py` | 294 | Google OAuth Service |
| `output_formatter.py` | 397 | Output Formatting Service for Workflow Results |
| `platform_brain_service.py` | 515 | Platform Brain source catalog for LangConfig-aware agents. |
| `presentation_service.py` | 771 | Presentation Generation Service |
| `scheduler_service.py` | 296 | Workflow Scheduler Service |
| `storage_estimator.py` | 311 | Storage Estimation Service |
| `token_counter.py` | 99 | Token counting service for accurate token measurement. |
| `token_tracking_service.py` | 60 | In-memory token tracking service used by LangChain callbacks. |
| `workflow_config_service.py` | 355 | Workflow Config Service for LangConfig. |
| `workspace_manager.py` | 555 | Workspace Manager for Organized File Storage |

## Migrations

| Fichier | Révision | Précède | Objet |
|---|---|---|---|
| `002_add_chat_session_index.py` | `002_chat_session_index` | `dbbae99c3f1c` | add index for chat sessions |
| `003_add_session_documents.py` | `003_session_documents` | `002_chat_session_index` | add session documents and cost tracking |
| `004_add_workspace_files.py` | `004_workspace_files` | `003_session_documents` | add workspace_files table for file metadata tracking |
| `005_add_workflow_debug_mode.py` | `005_workflow_debug_mode` | `004_workspace_files` | add debug_mode column to workflow_profiles |
| `006_add_skills_system.py` | `006_skills_system` | `005_workflow_debug_mode` | add skills system tables |
| `007_add_gpt_image_1_5.py` | `007_add_gpt_image_1_5` | `006_skills_system` | add gpt-image-1.5 tool template type |
| `008_add_oauth_tokens.py` | `008_oauth_tokens` | `007_add_gpt_image_1_5` | add oauth_tokens table for Google OAuth integration |
| `009_add_presentation_jobs.py` | `009_presentation_jobs` | `008_oauth_tokens` | add presentation_jobs table for tracking presentation generation |
| `010_add_workflow_output_path.py` | `010_workflow_output_path` | `009_presentation_jobs` | add custom_output_path column to workflow_profiles |
| `011_add_file_versions.py` | `011_file_versions` | `010_workflow_output_path` | add file_versions table for version tracking |
| `012_add_workflow_schedules.py` | `012_workflow_schedules` | `011_file_versions` | add workflow_schedules and scheduled_run_logs tables |
| `013_add_workflow_triggers.py` | `013_workflow_triggers` | `012_workflow_schedules` | add workflow_triggers and trigger_logs tables |
| `014_sync_tool_template_enums.py` | `014_sync_tool_enums` | `013_workflow_triggers` | sync all tool enum values to PostgreSQL |
| `015_pii_profiles.py` | `015_pii_profiles` | `014_sync_tool_enums` | create pii_profiles table |
| `016_add_gpt_image_2.py` | `016_add_gpt_image_2` | `015_pii_profiles` | add gpt-image-2 tool template type |
| `017_add_chat_session_project_id.py` | `017_add_chat_session_project_id` | `016_add_gpt_image_2` | add project scoping to chat sessions |
| `018_add_workflow_templates.py` | `018_add_workflow_templates` | `017_add_chat_session_project_id` | add workflow template metadata |
| `019_add_model_server_discovery.py` | `019_add_model_server_discovery` | `018_add_workflow_templates` | add model server discovery |
| `020_add_git_repositories.py` | `020_add_git_repositories` | `019_add_model_server_discovery` | add git_repositories table |
| `021_add_agent_runtimes.py` | `021_add_agent_runtimes` | `020_add_git_repositories` | add agent runtime columns |
| `022_add_hermes_drafts.py` | `022_add_hermes_drafts` | `021_add_agent_runtimes` | add hermes drafts |
| `023_durable_workflow_dispatch.py` | `023_durable_workflow_dispatch` | `022_add_hermes_drafts` | Persist workflow dispatch ownership and versioned attempt history. |
| `024_scope_skills.py` | `024_scope_skills` | `023_durable_workflow_dispatch` | Allow separately scoped project skills with the same name. |
| `025_workflow_evaluations.py` | `025_workflow_evaluations` | `024_scope_skills` | Persist fixture-versioned workflow evaluations and separate case metrics. |
| `026_subagent_jobs.py` | `026_subagent_jobs` | `025_workflow_evaluations` | Background workflow delegation using durable Task dispatch. |
| `dbbae99c3f1c_initial_schema.py` | `dbbae99c3f1c` | `None` | initial_schema |

## Dépendances entre paquets

Nombre d'importations de chaque paquet (ligne) vers un autre paquet (colonne).

| de \ vers | `api` | `constants` | `core` | `db` | `docs` | `egen` | `middleware` | `models` | `orchestration` | `schemas` | `services` | `skills` | `storage` | `tools` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `(racine)` | 30 |  | 6 | 3 |  |  | 2 | 2 |  |  | 10 |  |  |  |
| `api` |  | 1 | 43 | 36 |  |  | 1 | 98 |  | 1 | 58 |  |  | 4 |
| `core` |  | 1 |  | 15 |  |  |  | 39 |  |  | 37 |  |  | 7 |
| `db` |  |  | 3 |  |  |  |  | 7 |  |  |  |  |  |  |
| `models` |  |  | 4 | 25 |  |  |  |  |  |  |  |  |  |  |
| `schemas` |  | 1 |  |  |  |  |  | 8 |  |  |  |  |  |  |
| `services` | 4 |  | 15 | 12 |  |  |  | 43 |  | 1 |  |  |  | 2 |
| `tools` |  |  | 1 | 8 |  |  |  | 6 |  |  | 9 |  |  |  |

