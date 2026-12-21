# Code inatteignable (généré)

Fichier généré par `scripts/egen/find_dead_code.py` le 21 décembre 2026 sur la base `eb786cf` ; ne pas modifier à la main. Lecture et décisions : [experimental.md](experimental.md).

## Backend

Modules Python analysés : 263 ; atteignables depuis `main` : 227 ; inatteignables : 36

### Inatteignables et sans aucun test (32 modules, 11739 lignes)

- `api.mcp` (4 lignes)
- `api.mcp.config` (396 lignes)
- `core.agents.delegation` (501 lignes)
- `core.agents.specialized` (4 lignes)
- `core.agents.specialized.json_agent` (314 lignes)
- `core.agents.specialized.pandas_agent` (278 lignes)
- `core.agents.specialized.sql_agent` (213 lignes)
- `core.codegen.workflow_exporter_old` (2494 lignes)
- `core.context.compactor` (188 lignes)
- `core.context.content_blocks` (360 lignes)
- `core.context.runtime` (340 lignes)
- `core.http` (4 lignes)
- `core.http.adapter` (315 lignes)
- `core.http.bridge` (477 lignes)
- `core.middleware.advanced` (513 lignes)
- `core.middleware.presets` (442 lignes)
- `core.templates.general_purpose` (84 lignes)
- `core.utils.dynamic_prompts` (306 lignes)
- `core.utils.trustcall` (406 lignes)
- `core.workflows.graph` (433 lignes)
- `core.workflows.runner` (519 lignes)
- `core.workflows.supervisor` (340 lignes)
- `core.workflows.swarm` (499 lignes)
- `orchestration` (17 lignes)
- `orchestration.example_workflows` (11 lignes)
- `schemas.directive` (24 lignes)
- `schemas.mcp_content` (88 lignes)
- `schemas.workflow_blueprint` (412 lignes)
- `schemas.workflow_config` (829 lignes)
- `schemas.workflow_state` (374 lignes)
- `services.audit_service` (352 lignes)
- `services.deepagents_instrumentation` (202 lignes)

### Inatteignables mais cités par des tests (4 modules, 497 lignes)

- `core.middleware.dynamic_tools` (59 lignes)
- `core.tools.bigtool_registry` (56 lignes)
- `models.agent_config_schema` (354 lignes)
- `services.deepagents_middleware` (28 lignes)

### Scripts d'installation (points d'entrée hors de l'application, non comptés comme morts) : 4

- `db.add_project_id_column`
- `db.init_custom_tools`
- `db.init_deepagents`
- `db.seed_langconfig_dev`

## Frontend

Fichiers TypeScript analysés : 230 ; atteignables depuis `main.tsx` : 198 ; inatteignables : 32 (8011 lignes)

- `components/common/AgentChatTester.tsx` (517 lignes)
- `components/common/FormattedOutputViewer.tsx` (447 lignes)
- `components/common/blocks/index.ts` (11 lignes)
- `components/ui/AnimatedTextReveal.tsx` (241 lignes)
- `features/knowledge/ui/DocumentsView.tsx` (179 lignes)
- `features/memory/ui/MemoryManager.tsx` (284 lignes)
- `features/memory/ui/MemoryView.tsx` (410 lignes)
- `features/skills/index.ts` (20 lignes)
- `features/skills/ui/SkillCard.tsx` (139 lignes)
- `features/tools/ui/ToolEquipSidebar.tsx` (253 lignes)
- `features/tools/ui/ToolLibrary.tsx` (575 lignes)
- `features/workflows/canvas/FloatingCostPanel.tsx` (237 lignes)
- `features/workflows/canvas/MinimizableMetricsPanel.tsx` (247 lignes)
- `features/workflows/canvas/NodeThinkingOverlay.tsx` (311 lignes)
- `features/workflows/canvas/dialogs/WorkflowSettingsDialog.tsx` (679 lignes)
- `features/workflows/canvas/hooks/useWorkflowExecution.ts` (367 lignes)
- `features/workflows/canvas/hooks/useWorkflowManagement.ts` (274 lignes)
- `features/workflows/canvas/index.ts` (71 lignes)
- `features/workflows/canvas/toolbar/TabNavigation.tsx` (88 lignes)
- `features/workflows/execution/ExecutionEventLog.tsx` (301 lignes)
- `features/workflows/execution/ToolProgressIndicator.tsx` (135 lignes)
- `features/workflows/execution/WorkflowRunHistory.tsx` (288 lignes)
- `features/workflows/library/EmptyStateContent.tsx` (313 lignes)
- `features/workflows/library/QuickActionsPanel.tsx` (75 lignes)
- `features/workflows/ui/ExportDialog.tsx` (421 lignes)
- `features/workflows/ui/HITLApproval.tsx` (242 lignes)
- `features/workflows/ui/RecursionLimitModal.tsx` (342 lignes)
- `hooks/useTaskPolling.ts` (178 lignes)
- `lib/tauri-backend.ts` (69 lignes)
- `pages/ProjectsPage.tsx` (177 lignes)
- `types/customTools.ts` (104 lignes)
- `types/index.ts` (16 lignes)
