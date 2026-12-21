# Audit de l'extensibilité et des middlewares (T1.7)

| | |
|---|---|
| **Date** | 20 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Recherche des instanciations réelles de chaque classe de middleware (hors module et hors tests), lecture de `get_default_middleware`, `create_middleware_from_config`, `deepagent_factory.py`, des registres existants |
| **Terme** | Un *middleware* est un code qui s'insère avant ou après chaque appel de modèle ou d'outil d'un agent (journaliser, filtrer les outils, masquer des données…). Voir le [glossaire](../10-GLOSSAIRE.md). |

## 1. Deux chemins de création d'agents, deux régimes de middleware

```
Agent de workflow (core/agents/factory.py)                Agent profond (services/deepagent_factory.py)
        │                                                         │
        ▼                                                         ▼
get_default_middleware()  +  create_middleware_from_config()     middlewares OFFICIELS de la bibliothèque Deep Agents
(bibliothèque MAISON : core/middleware/core.py,                  (liste de tâches, système de fichiers, sous-agents,
 tool_selection.py, question_detection.py)                        résumé) + interpréteur QuickJS en option
        │                                                         aucune classe de core/middleware/ (hors outils créés
        ▼                                                         par DeepAgentsMiddlewareFactory)
 create_agent(…, middleware=[…])
```

La bibliothèque maison de `core/middleware/` pèse **4 150 lignes** (7 modules). Elle ne sert **que** les agents de workflow, et seulement en partie.

## 2. État de chaque middleware maison

| Statut | Middlewares | Remarque |
|---|---|---|
| **Actifs par défaut** (agents de workflow, `get_default_middleware`) | `TimestampMiddleware`, `ProjectContextMiddleware`, `LoggingMiddleware`, `QuestionDetectionMiddleware`, `PermissionBasedToolMiddleware`, `ContextBasedToolMiddleware` | Voir constats E-1 et E-2 |
| **Disponibles par configuration** (`create_middleware_from_config`, champ `type`) | `validation`, `cost_tracking`, `summarization`, `human_in_the_loop`, `tool_retry`, `pii`, `model_retry`, `model_fallback`, `content_moderation`, `context_summarization` | Les quatre derniers enveloppent les middlewares officiels de LangChain |
| **Option explicite** | `ModelRouter` (`routing.py`) | Seulement si `enable_model_routing` est vrai dans la configuration de l'agent |
| **Non câblés** (jamais instanciés par l'application) | `advanced.py` en entier (`MultiModelRoutingMiddleware`, `RateLimitMiddleware` maison, `CachingMiddleware`, `ABTestingMiddleware`, `MetricsMiddleware`, `SecurityMiddleware`), `DynamicToolMiddleware`, `ClassificationBasedToolMiddleware`, `AllowBlockListMiddleware`, `ComprehensiveToolSelectionMiddleware`, `AlwaysAskMiddleware`, tout `presets.py` (`MiddlewarePreset`, 490 lignes) | 1 600 lignes environ de code disponible mais inutilisé |
| **Agent profond** | Aucun middleware maison ; la bibliothèque Deep Agents fournit liste de tâches, fichiers, sous-agents ; l'approbation passe par `interrupt_on`, pas par `HumanInTheLoopMiddleware` maison | `HumanInTheLoopMiddleware` maison n'est jamais utilisé par ce chemin |

## 3. Constats

| # | Constat | Gravité | Tâche |
|---|---|---|---|
| E-1 | `LoggingMiddleware(log_inputs=True, log_outputs=True)` est **actif par défaut** : il écrit dans les journaux (niveau INFO) le nombre de messages et un **aperçu du contenu** des entrées et sorties du modèle. Les journaux contiennent donc des extraits de conversations, possiblement des données personnelles. | Moyenne | T8.1 (masquage), T4.9 |
| E-2 | `PermissionBasedToolMiddleware` filtre les outils selon `runtime.context.user_role`, mais **l'application ne fournit jamais ce contexte** (le paramètre `context_schema` est commenté avec un `TODO` dans `core/agents/factory.py`). De plus ses listes d'outils « réservés aux administrateurs » (`delete_file`, `deploy_code`, `modify_infrastructure`…) **ne correspondent à aucun outil existant**. Le mécanisme est décoratif : il ne protège rien. | Haute (fausse impression de sécurité) | T4.4, T4.6 |
| E-3 | `HumanInTheLoopMiddleware` maison, `SecurityMiddleware`, `RateLimitMiddleware` maison existent mais ne sont jamais utilisés : ne pas s'appuyer sur eux | Information | T1.9 |
| E-4 | Les agents profonds (chemin du chat et de l'API de création d'agents) **ne passent par aucun middleware maison** : un mécanisme ajouté à la bibliothèque maison (par exemple une règle d'approbation) ne s'applique pas à eux. Les contrôles du fork doivent donc se brancher aux **deux** chemins (ou, mieux, au niveau des **outils**, voir T4.6). | Haute | T4.6, T4.11 |
| E-5 | Le recours au `matcher` de compétences (`core/skills/matcher.py`) utilise le modèle d'embeddings **OpenAI** `text-embedding-3-small` par défaut : une dépendance en ligne de plus pour le mode hors ligne | Moyenne | T2.12, T7.3 |
| E-6 | Les « crochets » historiques (`migrate_hook_to_middleware`) témoignent d'une ancienne API : code de transition | Faible | T1.9 |
| E-7 | La documentation amont `docs/MIDDLEWARE_COMPATIBILITY.md` décrit la compatibilité avec LangChain 1.x ; elle reste valable pour les middlewares officiels | Information | — |

## 4. Points d'extension disponibles

| Point d'extension | Comment l'étendre | Stabilité | Risque de conflit avec l'amont | Usage prévu dans le fork |
|---|---|---|---|---|
| **Registre de moteurs** (`core/runtimes/__init__.py`, `register_runtime`) | Écrire une classe `AgentRuntime` et l'enregistrer | Bonne (interface documentée dans `docs/RUNTIME_SCHEMA.md`) | Faible | ADR-003 : conserver LangGraph ; ajouter des garde-fous par un moteur « enveloppe » si utile |
| **Registre de gestionnaires de tâches** (`@register_handler("type")` dans `core/task_queue.py`) | Fonction asynchrone enregistrée par nom de type | Bonne | Faible | **Gestionnaire `egen_run`** (ADR-018), livraison d'événements |
| **Routeurs HTTP** (`app.include_router` dans `main.py`) | Un routeur FastAPI par module | Bonne | Une ligne à ajouter dans `main.py` | API `/v1` (T5.1 et suivantes) |
| **Gestionnaires d'erreurs** (`register_error_handlers`) | Ajouter un gestionnaire d'exception | Bonne | Faible | Erreurs `problem+json` de `/v1` |
| **Outils natifs** (liste dans `tools/native_tools.py`, outils dans `core/tools/`) | Ajouter une fonction `@tool` et l'enregistrer dans la liste | Moyenne (liste en dur) | **Moyenne** (fichier de 1 600 lignes partagé) | Éviter : passer par le registre de connecteurs et MCP (ADR-015) |
| **Gabarits d'outils personnalisés** (`core/tools/templates.py`, `factory.py`) | Ajouter un gabarit et un constructeur | Moyenne | Moyenne | Éviter ; préférer le contrat de connecteur |
| **MCP** (`schemas/mcp_tools.py`, `services/mcp_manager.py`) | Ajouter une définition de serveur | **Limitée** : processus locaux seulement | Moyenne | Ajouter le transport HTTP (T5.11) dans `backend/egen/` |
| **Middlewares de workflow** (`create_middleware_from_config`) | Ajouter un type dans la fonction | Moyenne (fonction de 125 lignes à brancher) | Moyenne | Brancher les contrôles de gouvernance au niveau des **outils** plutôt qu'ici (E-4) |
| **Types de nœuds de workflow** (`executor.py`, 3 305 lignes) | Modifier l'exécuteur | **Faible** : types codés en dur | **Élevée** | Éviter |
| **Compétences** (`core/skills/registry.py`, `loader.py`, dossier `skills/builtin/`) | Déposer un fichier de compétence | Bonne | Faible | Compétences propres au fork dans un dossier dédié |
| **Modèles d'agents et recettes de workflow** (`core/agents/templates*.py`, `core/templates/workflow_recipes.py`) | Ajouter une entrée | Bonne | Moyenne | Définitions en code (T7.2), agents de référence (T7.10) |
| **Événements d'exécution** (`core/workflows/events/emitter.py`) | S'abonner ou ajouter des types | Moyenne | Moyenne | Source des événements de `/v1` (T5.4) |
| **Création d'agents profonds** (`DeepAgentFactory`) | Paramètres de configuration (`DeepAgentConfig`) | Bonne | Moyenne | Point d'insertion des budgets et garde-fous (T3.9) |

**Règle du fork :** privilégier les points d'extension à **faible risque de conflit** (registres, routeurs, gestionnaires de tâches, compétences), isoler le code dans `backend/egen/`, et **ne pas** modifier l'exécuteur de workflows ni la liste d'outils natifs, sauf nécessité de sécurité (T4.8).

## 5. Ce que cet audit change dans le plan

| Tâche | Changement |
|---|---|
| T4.4, T4.6 | Ne **pas** réutiliser `PermissionBasedToolMiddleware` (décoratif) ; appliquer la décision d'autorisation et la classe de risque **au niveau de l'exécution d'un outil**, commun aux deux chemins d'agents (E-4) |
| T4.11 | Même remarque : la défense contre l'injection s'applique sur les résultats d'outils, pas sur des middlewares propres à un seul chemin |
| T8.1 | Masquer les aperçus de contenu écrits par `LoggingMiddleware`, ou le désactiver par défaut (E-1) |
| T1.9 | Candidats à suppression : `advanced.py`, `dynamic_tools.py`, `presets.py`, `AlwaysAskMiddleware`, `migrate_hook_to_middleware` |

## 6. Limites de cet audit
- « Jamais instancié » signifie : aucune construction par l'application hors du module et hors des tests. Un usage par chargement dynamique par nom ne serait pas détecté (aucun `importlib` repéré sur ces classes).
- Le comportement des middlewares officiels de LangChain n'a pas été audité ici.
