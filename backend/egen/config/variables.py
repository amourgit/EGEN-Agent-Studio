# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Registre de toutes les variables d'environnement de la plateforme (tâche T2.6).

Source unique pour : la validation au démarrage (`validate.py`), la documentation générée
(`docs/egen/operations/variables.md`, par `scripts/egen/gen_variables_doc.py`) et le contrôle automatique qui vérifie que
toute variable lue par le code est déclarée ici (`tests/egen/test_config.py`).
"""

from __future__ import annotations

from dataclasses import dataclass

ENVIRONMENTS = ("development", "test", "staging", "production")
HARDENED_ENVIRONMENTS = ("staging", "production")


@dataclass(frozen=True)
class Variable:
    name: str
    group: str
    kind: str  # str | int | float | bool | url | choice
    description: str
    default: str | None = None  # None : pas de valeur par défaut, ou défaut défini dans le code (voir description)
    secret: bool = False
    owner: str = "amont"  # amont (LangConfig) | egen | docker | interface
    choices: tuple[str, ...] = ()
    required_in: tuple[str, ...] = ()  # environnements où la variable est obligatoire en mode strict


G_APP, G_DB, G_MODELS, G_LIMITS, G_HISTORY, G_AUDIT, G_INTEG, G_UI, G_LAUNCH, G_EGEN = (
    "Application", "Base de données", "Modèles et connaissance", "Performance et limites", "Historique d'exécutions",
    "Journal d'audit", "Intégrations", "Interface web", "Lancement", "EGEN (nouveau)",
)

VARIABLES: tuple[Variable, ...] = (
    # ---- Application
    Variable("ENVIRONMENT", G_APP, "choice", "Environnement d'exécution. Obligatoire en mode strict ; conditionne les contrôles de production.", "development", choices=ENVIRONMENTS, required_in=ENVIRONMENTS),
    Variable("DEBUG", G_APP, "bool", "Journalisation détaillée (niveau DEBUG). Vaut vrai si absent dans l'original : doit être `false` en staging et production.", "true"),
    Variable("ENABLE_EXPERIMENTAL_LOCAL_APIS", G_APP, "bool", "Ouvre les routes expérimentales (Hermes, Codex, cerveau de plateforme), réservées à la boucle locale. Doit rester `false` en staging et production.", "false"),
    Variable("APP_ENCRYPTION_KEY", G_APP, "str", "Clé de chiffrement des secrets stockés en base. Obligatoire en staging et production ; la clé par défaut publique est refusée.", secret=True, required_in=HARDENED_ENVIRONMENTS),
    Variable("DEFAULT_MODEL", G_MODELS, "str", "Modèle de langage par défaut."),
    Variable("DEFAULT_TEMPERATURE", G_MODELS, "float", "Température par défaut des modèles."),
    Variable("MAX_TOKENS", G_MODELS, "int", "Nombre maximal de jetons par réponse."),
    Variable("ENABLE_DEFAULT_MIDDLEWARE", G_APP, "bool", "Active les middlewares par défaut des agents de workflow."),
    Variable("WORKSPACE_PATH", G_APP, "str", "Dossier de travail des fichiers produits par les agents."),
    # ---- Base de données
    Variable("DATABASE_URL", G_DB, "url", "Adresse PostgreSQL (synchrone). Obligatoire en staging et production : l'adresse par défaut contient des identifiants publics.", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig", secret=True, required_in=HARDENED_ENVIRONMENTS),
    Variable("ASYNC_DB_URL", G_DB, "url", "Adresse PostgreSQL asynchrone (points de sauvegarde) ; déduite de DATABASE_URL si absente.", secret=True),
    Variable("DB_POOL_SIZE", G_DB, "int", "Taille du pool de connexions."),
    Variable("DB_MAX_OVERFLOW", G_DB, "int", "Connexions supplémentaires au-delà du pool."),
    Variable("SQL_ECHO", G_DB, "bool", "Journalise toutes les requêtes SQL (développement seulement)."),
    Variable("LOG_SLOW_QUERIES", G_DB, "bool", "Journalise les requêtes lentes."),
    Variable("SLOW_QUERY_THRESHOLD", G_DB, "float", "Seuil des requêtes lentes, en secondes."),
    Variable("TEST_DATABASE_URL", G_DB, "url", "Base utilisée par les tests (tests seulement).", secret=True),
    Variable("POSTGRES_DB", G_DB, "str", "Nom de la base du conteneur PostgreSQL.", owner="docker"),
    Variable("POSTGRES_USER", G_DB, "str", "Utilisateur du conteneur PostgreSQL.", owner="docker"),
    Variable("POSTGRES_PASSWORD", G_DB, "str", "Mot de passe du conteneur PostgreSQL.", secret=True, owner="docker"),
    Variable("POSTGRES_PORT", G_DB, "int", "Port publié par le conteneur PostgreSQL.", "5433", owner="docker"),
    Variable("BACKUP_DIR", G_DB, "str", "Dossier de destination des sauvegardes (`backup_database.py`)."),
    # ---- Modèles et connaissance
    Variable("OPENAI_API_KEY", G_MODELS, "str", "Clé OpenAI. Sa présence active aussi les embeddings en ligne (constat RM-3).", secret=True),
    Variable("ANTHROPIC_API_KEY", G_MODELS, "str", "Clé Anthropic.", secret=True),
    Variable("GOOGLE_API_KEY", G_MODELS, "str", "Clé Google (Gemini).", secret=True),
    Variable("GEMINI_API_KEY", G_MODELS, "str", "Clé Gemini (alias).", secret=True),
    Variable("ANTHROPIC_MANAGED_ENVIRONMENT_ID", G_MODELS, "str", "Identifiant d'environnement du moteur « Anthropic Managed Agents » (désactivé hors ligne, ADR-003)."),
    Variable("LANGSMITH_API_KEY", G_MODELS, "str", "Clé LangSmith (traçage), facultative.", secret=True),
    Variable("LANGSMITH_PROJECT", G_MODELS, "str", "Projet LangSmith."),
    Variable("LITELLM_PROXY_URL", G_MODELS, "url", "Adresse du proxy LiteLLM pour la reformulation de requêtes (HyDE)."),
    Variable("LITELLM_API_KEY", G_MODELS, "str", "Clé du proxy LiteLLM.", secret=True),
    Variable("EMBEDDING_MODEL", G_MODELS, "str", "Modèle d'embeddings. **Sans effet** sur la chaîne de connaissance de l'amont (constat RM-3)."),
    Variable("CHUNK_SIZE", G_MODELS, "int", "Taille des fragments. **Sans effet** (constat RM-8).", "1000"),
    Variable("CHUNK_OVERLAP", G_MODELS, "int", "Recouvrement des fragments. **Sans effet** (constat RM-8).", "200"),
    # ---- Performance et limites
    Variable("PERFORMANCE_MONITORING_ENABLED", G_LIMITS, "bool", "Mesure la durée des requêtes."),
    Variable("SLOW_REQUEST_THRESHOLD_MS", G_LIMITS, "int", "Seuil des requêtes lentes, en millisecondes."),
    Variable("LOG_ALL_REQUESTS", G_LIMITS, "bool", "Journalise toutes les requêtes."),
    Variable("RATE_LIMIT_ENABLED", G_LIMITS, "bool", "Active la limitation de débit (par adresse IP, en mémoire)."),
    Variable("RATE_LIMIT_REQUESTS_PER_MINUTE", G_LIMITS, "int", "Requêtes par minute et par adresse.", "60"),
    Variable("RATE_LIMIT_CLEANUP_INTERVAL", G_LIMITS, "int", "Intervalle de nettoyage du limiteur, en secondes."),
    # ---- Historique
    Variable("MAX_EXECUTION_HISTORY_PER_WORKFLOW", G_HISTORY, "int", "Nombre maximal d'exécutions conservées par workflow."),
    Variable("EXECUTION_HISTORY_RETENTION_DAYS", G_HISTORY, "int", "Durée de conservation de l'historique, en jours."),
    Variable("AUTO_CLEANUP_EXECUTION_HISTORY", G_HISTORY, "bool", "Nettoie automatiquement l'historique."),
    # ---- Audit
    Variable("AUDIT_LOG_ENABLED", G_AUDIT, "bool", "Active le journal d'audit (jamais écrit dans l'amont, constat M12)."),
    Variable("AUDIT_LOG_TRACK_IP", G_AUDIT, "bool", "Enregistre l'adresse IP."),
    Variable("AUDIT_LOG_TRACK_USER_AGENT", G_AUDIT, "bool", "Enregistre l'agent utilisateur."),
    # ---- Intégrations
    Variable("GITHUB_TOKEN", G_INTEG, "str", "Jeton GitHub (dépôts).", secret=True),
    Variable("GITHUB_PERSONAL_ACCESS_TOKEN", G_INTEG, "str", "Jeton GitHub pour le serveur MCP `github`.", secret=True),
    Variable("GITLAB_TOKEN", G_INTEG, "str", "Jeton GitLab.", secret=True),
    Variable("GITLAB_URL", G_INTEG, "url", "Adresse de l'instance GitLab."),
    Variable("GITLAB_MCP_URL", G_INTEG, "url", "Adresse du serveur MCP GitLab."),
    Variable("ATLASSIAN_SITE_URL", G_INTEG, "url", "Adresse du site Atlassian (MCP)."),
    Variable("ATLASSIAN_USER_EMAIL", G_INTEG, "str", "Compte Atlassian (MCP)."),
    Variable("GOOGLE_CLIENT_ID", G_INTEG, "str", "Identifiant OAuth Google (présentations)."),
    Variable("GOOGLE_CLIENT_SECRET", G_INTEG, "str", "Secret OAuth Google.", secret=True),
    Variable("GOOGLE_REDIRECT_URI", G_INTEG, "url", "Adresse de retour OAuth Google."),
    Variable("SLACK_WEBHOOK_URL", G_INTEG, "url", "Webhook Slack des outils de notification.", secret=True),
    Variable("DISCORD_WEBHOOK_URL", G_INTEG, "url", "Webhook Discord des outils de notification.", secret=True),
    # ---- Interface (lues à la compilation)
    Variable("VITE_API_BASE_URL", G_UI, "url", "Adresse de l'API **fixée à la compilation** de l'interface (constat F-1 ; rendue dynamique par T2.3).", owner="interface"),
    Variable("VITE_ALLOWED_HOSTS", G_UI, "str", "Hôtes autorisés par le serveur de développement Vite.", owner="interface"),
    # ---- Lancement
    Variable("HOST", G_LAUNCH, "str", "Adresse d'écoute du lanceur `python -m egen.bootstrap`.", "127.0.0.1", owner="egen"),
    Variable("PORT", G_LAUNCH, "int", "Port d'écoute du lanceur (défaut selon le rôle : 8780, 8781, 8782).", owner="egen"),
    # ---- EGEN
    Variable("EGEN_ROLE", G_EGEN, "choice", "Rôle du processus (voir `operations/roles-de-processus.md`). Sa présence active le mode **strict** de validation.", "all", owner="egen", choices=("all", "api", "worker", "scheduler", "delivery", "migrate")),
    Variable("EGEN_AUTH_MODE", G_EGEN, "choice", "Authentification : jetons de service, OIDC, les deux, ou aucune (développement seulement).", choices=("tokens", "oidc", "tokens+oidc", "none"), owner="egen"),
    Variable("EGEN_RISKY_TOOLS", G_EGEN, "str", "Outils à risque activés hors développement : `mcp`, `codex` (séparés par des virgules).", owner="egen"),
    Variable("EGEN_TOOLS_CONFINE", G_EGEN, "bool", "Confiner la lecture de fichiers à l'espace de travail (défaut : hors développement ou avec authentification).", owner="egen"),
    Variable("EGEN_TOOLS_ALLOWED_PATHS", G_EGEN, "str", "Dossiers absolus supplémentaires lisibles par les outils.", owner="egen"),
    Variable("EGEN_MCP_ALLOWED_COMMANDS", G_EGEN, "str", "Exécutables admis pour les serveurs MCP (défaut `npx,node,uvx,python,python3`).", owner="egen"),
    Variable("APP_ENCRYPTION_KEYS_OLD", G_EGEN, "str", "Anciennes clés de chiffrement, séparées par des virgules, pendant une rotation.", secret=True, owner="egen"),
    Variable("EGEN_WEBHOOK_MAX_BYTES", G_EGEN, "int", "Taille maximale d'un webhook entrant (défaut 262144).", owner="egen"),
    Variable("EGEN_MAX_BODY_MB", G_EGEN, "int", "Taille maximale d'une requête hors envoi de fichier, en Mo (défaut 10).", owner="egen"),
    Variable("EGEN_MAX_UPLOAD_MB", G_EGEN, "int", "Taille maximale d'un envoi de fichier, en Mo (défaut 100).", owner="egen"),
    Variable("EGEN_APPROVALS", G_EGEN, "bool", "`true` : approbation aussi sans authentification (toujours active en production et pour les connecteurs).", owner="egen"),
    Variable("EGEN_APPROVAL_CLASSES", G_EGEN, "str", "`write` : exiger aussi une approbation pour les écritures (les actions destructives l'exigent toujours).", owner="egen"),
    Variable("EGEN_APPROVAL_TOOLS", G_EGEN, "str", "Noms d'outils exigeant en plus une approbation.", owner="egen"),
    Variable("EGEN_APPROVAL_TIMEOUT_SECONDS", G_EGEN, "int", "Délai de réponse avant refus (défaut 900).", owner="egen"),
    Variable("EGEN_CONNECTOR_HEALTH_SECONDS", G_EGEN, "int", "Période de surveillance des connecteurs, en secondes (défaut 30).", owner="egen"),
    Variable("EGEN_DRY_RUN_UNSUPPORTED", G_EGEN, "choice", "En simulation, outil sans simulation : `block` (défaut) ou `simulate` (réponse factice, rien n'est envoyé).", choices=("block", "simulate"), owner="egen"),
    Variable("EGEN_MCP_HTTP_CONFIG", G_EGEN, "str", "Fichier JSON des serveurs MCP distants (voir `operations/mcp-distant.md`).", owner="egen"),
    Variable("EGEN_EGRESS_ALLOW", G_EGEN, "str", "Destinations internes autorisées aux outils : `hôte[:port]`, `*.domaine`, plages CIDR, séparées par des virgules.", owner="egen"),
    Variable("EGEN_EGRESS_PUBLIC", G_EGEN, "bool", "`false` : aucune sortie publique pour les outils (défaut `true`).", owner="egen"),
    Variable("EGEN_EGRESS_PUBLIC_PORTS", G_EGEN, "str", "Ports admis vers des destinations publiques (défaut `80,443,8080,8443`).", owner="egen"),
    Variable("EGEN_CORS_ORIGINS", G_EGEN, "str", "Origines web admises, séparées par des virgules. Vide : outils de développement en `development`, aucune ailleurs.", owner="egen"),
    Variable("EGEN_OIDC_ISSUER", G_EGEN, "str", "Émetteur attendu des jetons OIDC.", owner="egen"),
    Variable("EGEN_OIDC_AUDIENCE", G_EGEN, "str", "Audience attendue des jetons OIDC.", owner="egen"),
    Variable("EGEN_OIDC_JWKS_URL", G_EGEN, "str", "Adresse des clés publiques de signature (JWKS).", owner="egen"),
    Variable("EGEN_OIDC_ALGORITHMS", G_EGEN, "str", "Algorithmes de signature acceptés, séparés par des virgules (défaut `RS256`).", owner="egen"),
    Variable("EGEN_SECRETS_FROM_FILE", G_EGEN, "str", "Interne : écrite par la plateforme (noms des secrets lus depuis `*_FILE`). Ne pas la définir.", owner="egen"),
    Variable("EGEN_STRICT_STARTUP", G_EGEN, "bool", "Refuse de démarrer si la base, les points de sauvegarde, les travailleurs ou le planificateur n'initialisent pas. Défaut : vrai en staging et production, faux sinon.", owner="egen"),
)

BY_NAME = {v.name: v for v in VARIABLES}
# Variables du système d'exploitation lues par le code, hors périmètre du registre.
OS_VARIABLES = frozenset({"APPDATA"})
