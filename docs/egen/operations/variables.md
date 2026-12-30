# Variables d'environnement (généré)

Fichier généré par `scripts/egen/gen_variables_doc.py` à partir de `backend/egen/config/variables.py` ; **ne pas modifier à la main**.
Un contrôle automatique (`backend/tests/egen/test_config.py`) vérifie que ce fichier est à jour et que toute variable lue par le code y figure.

## Comment la configuration est lue

1. Les variables de l'environnement du processus ; à défaut, le fichier `.env` à la racine du dépôt.
2. **Mode strict** : dès que `EGEN_ROLE` est défini (lanceur `python -m egen.bootstrap`, conteneurs), toute erreur ci-dessous **empêche le démarrage** avec un message qui dit quoi corriger.
3. **Mode tolérant** : lancement historique `uvicorn main:app` sans `EGEN_ROLE` ; les mêmes problèmes sont signalés en avertissements.

## Secrets par fichier

Toute variable marquée « Secret » (hors variables du conteneur PostgreSQL) accepte la forme `<NOM>_FILE` : le chemin absolu d'un fichier contenant la valeur. Voir [secrets.md](secrets.md).

### Règles du mode strict

- `ENVIRONMENT` est obligatoire (`development`, `test`, `staging`, `production`).
- En staging et production : `DEBUG=false`, `ENABLE_EXPERIMENTAL_LOCAL_APIS=false`, `APP_ENCRYPTION_KEY` et `DATABASE_URL` définies, identifiants par défaut de la base refusés.
- Types vérifiés (entier, nombre, booléen, adresse, valeur parmi une liste).
- Une variable `EGEN_*` inconnue, ou une clé inconnue du fichier `.env`, est signalée avec une suggestion (faute de frappe probable).
- `EGEN_STRICT_STARTUP` (vrai par défaut en staging et production) : un échec d'initialisation de la base, des points de sauvegarde, des travailleurs ou du planificateur arrête le démarrage au lieu de continuer en mode dégradé.

## Application

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `ENVIRONMENT` | choice (development, test, staging, production) | `development` | tous | non | Environnement d'exécution. Obligatoire en mode strict ; conditionne les contrôles de production. |
| `DEBUG` | bool | `true` | — | non | Journalisation détaillée (niveau DEBUG). Vaut vrai si absent dans l'original : doit être `false` en staging et production. |
| `ENABLE_EXPERIMENTAL_LOCAL_APIS` | bool | `false` | — | non | Ouvre les routes expérimentales (Hermes, Codex, cerveau de plateforme), réservées à la boucle locale. Doit rester `false` en staging et production. |
| `APP_ENCRYPTION_KEY` | str | — | staging, production | oui | Clé de chiffrement des secrets stockés en base. Obligatoire en staging et production ; la clé par défaut publique est refusée. |
| `ENABLE_DEFAULT_MIDDLEWARE` | bool | — | — | non | Active les middlewares par défaut des agents de workflow. |
| `WORKSPACE_PATH` | str | — | — | non | Dossier de travail des fichiers produits par les agents. |

## Modèles et connaissance

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `DEFAULT_MODEL` | str | — | — | non | Modèle de langage par défaut. |
| `DEFAULT_TEMPERATURE` | float | — | — | non | Température par défaut des modèles. |
| `MAX_TOKENS` | int | — | — | non | Nombre maximal de jetons par réponse. |
| `OPENAI_API_KEY` | str | — | — | oui | Clé OpenAI. Sa présence active aussi les embeddings en ligne (constat RM-3). |
| `ANTHROPIC_API_KEY` | str | — | — | oui | Clé Anthropic. |
| `GOOGLE_API_KEY` | str | — | — | oui | Clé Google (Gemini). |
| `GEMINI_API_KEY` | str | — | — | oui | Clé Gemini (alias). |
| `ANTHROPIC_MANAGED_ENVIRONMENT_ID` | str | — | — | non | Identifiant d'environnement du moteur « Anthropic Managed Agents » (désactivé hors ligne, ADR-003). |
| `LANGSMITH_API_KEY` | str | — | — | oui | Clé LangSmith (traçage), facultative. |
| `LANGSMITH_PROJECT` | str | — | — | non | Projet LangSmith. |
| `LITELLM_PROXY_URL` | url | — | — | non | Adresse du proxy LiteLLM pour la reformulation de requêtes (HyDE). |
| `LITELLM_API_KEY` | str | — | — | oui | Clé du proxy LiteLLM. |
| `EMBEDDING_MODEL` | str | — | — | non | Modèle d'embeddings. **Sans effet** sur la chaîne de connaissance de l'amont (constat RM-3). |
| `CHUNK_SIZE` | int | `1000` | — | non | Taille des fragments. **Sans effet** (constat RM-8). |
| `CHUNK_OVERLAP` | int | `200` | — | non | Recouvrement des fragments. **Sans effet** (constat RM-8). |

## Base de données

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `DATABASE_URL` | url | `postgresql://langconfig:langconfig_dev@localhost:5433/langconfig` | staging, production | oui | Adresse PostgreSQL (synchrone). Obligatoire en staging et production : l'adresse par défaut contient des identifiants publics. |
| `ASYNC_DB_URL` | url | — | — | oui | Adresse PostgreSQL asynchrone (points de sauvegarde) ; déduite de DATABASE_URL si absente. |
| `DB_POOL_SIZE` | int | — | — | non | Taille du pool de connexions. |
| `DB_MAX_OVERFLOW` | int | — | — | non | Connexions supplémentaires au-delà du pool. |
| `SQL_ECHO` | bool | — | — | non | Journalise toutes les requêtes SQL (développement seulement). |
| `LOG_SLOW_QUERIES` | bool | — | — | non | Journalise les requêtes lentes. |
| `SLOW_QUERY_THRESHOLD` | float | — | — | non | Seuil des requêtes lentes, en secondes. |
| `TEST_DATABASE_URL` | url | — | — | oui | Base utilisée par les tests (tests seulement). |
| `POSTGRES_DB` | str | — | — | non | Nom de la base du conteneur PostgreSQL. |
| `POSTGRES_USER` | str | — | — | non | Utilisateur du conteneur PostgreSQL. |
| `POSTGRES_PASSWORD` | str | — | — | oui | Mot de passe du conteneur PostgreSQL. |
| `POSTGRES_PORT` | int | `5433` | — | non | Port publié par le conteneur PostgreSQL. |
| `BACKUP_DIR` | str | — | — | non | Dossier de destination des sauvegardes (`backup_database.py`). |

## Performance et limites

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `PERFORMANCE_MONITORING_ENABLED` | bool | — | — | non | Mesure la durée des requêtes. |
| `SLOW_REQUEST_THRESHOLD_MS` | int | — | — | non | Seuil des requêtes lentes, en millisecondes. |
| `LOG_ALL_REQUESTS` | bool | — | — | non | Journalise toutes les requêtes. |
| `RATE_LIMIT_ENABLED` | bool | — | — | non | Active la limitation de débit (par adresse IP, en mémoire). |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | int | `60` | — | non | Requêtes par minute et par adresse. |
| `RATE_LIMIT_CLEANUP_INTERVAL` | int | — | — | non | Intervalle de nettoyage du limiteur, en secondes. |

## Historique d'exécutions

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `MAX_EXECUTION_HISTORY_PER_WORKFLOW` | int | — | — | non | Nombre maximal d'exécutions conservées par workflow. |
| `EXECUTION_HISTORY_RETENTION_DAYS` | int | — | — | non | Durée de conservation de l'historique, en jours. |
| `AUTO_CLEANUP_EXECUTION_HISTORY` | bool | — | — | non | Nettoie automatiquement l'historique. |

## Journal d'audit

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `AUDIT_LOG_ENABLED` | bool | — | — | non | Active le journal d'audit (jamais écrit dans l'amont, constat M12). |
| `AUDIT_LOG_TRACK_IP` | bool | — | — | non | Enregistre l'adresse IP. |
| `AUDIT_LOG_TRACK_USER_AGENT` | bool | — | — | non | Enregistre l'agent utilisateur. |

## Intégrations

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `GITHUB_TOKEN` | str | — | — | oui | Jeton GitHub (dépôts). |
| `GITHUB_PERSONAL_ACCESS_TOKEN` | str | — | — | oui | Jeton GitHub pour le serveur MCP `github`. |
| `GITLAB_TOKEN` | str | — | — | oui | Jeton GitLab. |
| `GITLAB_URL` | url | — | — | non | Adresse de l'instance GitLab. |
| `GITLAB_MCP_URL` | url | — | — | non | Adresse du serveur MCP GitLab. |
| `ATLASSIAN_SITE_URL` | url | — | — | non | Adresse du site Atlassian (MCP). |
| `ATLASSIAN_USER_EMAIL` | str | — | — | non | Compte Atlassian (MCP). |
| `GOOGLE_CLIENT_ID` | str | — | — | non | Identifiant OAuth Google (présentations). |
| `GOOGLE_CLIENT_SECRET` | str | — | — | oui | Secret OAuth Google. |
| `GOOGLE_REDIRECT_URI` | url | — | — | non | Adresse de retour OAuth Google. |
| `SLACK_WEBHOOK_URL` | url | — | — | oui | Webhook Slack des outils de notification. |
| `DISCORD_WEBHOOK_URL` | url | — | — | oui | Webhook Discord des outils de notification. |

## Interface web

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `VITE_API_BASE_URL` | url | — | — | non | Adresse de l'API **fixée à la compilation** de l'interface (constat F-1 ; rendue dynamique par T2.3). |
| `VITE_ALLOWED_HOSTS` | str | — | — | non | Hôtes autorisés par le serveur de développement Vite. |

## Lancement

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `HOST` | str | `127.0.0.1` | — | non | Adresse d'écoute du lanceur `python -m egen.bootstrap`. |
| `PORT` | int | — | — | non | Port d'écoute du lanceur (défaut selon le rôle : 8780, 8781, 8782). |

## EGEN (nouveau)

| Variable | Type | Défaut | Obligatoire en | Secret | Rôle |
|---|---|---|---|---|---|
| `EGEN_ROLE` | choice (all, api, worker, scheduler, delivery, migrate) | `all` | — | non | Rôle du processus (voir `operations/roles-de-processus.md`). Sa présence active le mode **strict** de validation. |
| `EGEN_AUTH_MODE` | choice (tokens, oidc, tokens+oidc, none) | — | — | non | Authentification : jetons de service, OIDC, les deux, ou aucune (développement seulement). |
| `EGEN_RISKY_TOOLS` | str | — | — | non | Outils à risque activés hors développement : `mcp`, `codex` (séparés par des virgules). |
| `EGEN_TOOLS_CONFINE` | bool | — | — | non | Confiner la lecture de fichiers à l'espace de travail (défaut : hors développement ou avec authentification). |
| `EGEN_TOOLS_ALLOWED_PATHS` | str | — | — | non | Dossiers absolus supplémentaires lisibles par les outils. |
| `EGEN_MCP_ALLOWED_COMMANDS` | str | — | — | non | Exécutables admis pour les serveurs MCP (défaut `npx,node,uvx,python,python3`). |
| `APP_ENCRYPTION_KEYS_OLD` | str | — | — | oui | Anciennes clés de chiffrement, séparées par des virgules, pendant une rotation. |
| `EGEN_WEBHOOK_MAX_BYTES` | int | — | — | non | Taille maximale d'un webhook entrant (défaut 262144). |
| `EGEN_MAX_BODY_MB` | int | — | — | non | Taille maximale d'une requête hors envoi de fichier, en Mo (défaut 10). |
| `EGEN_MAX_UPLOAD_MB` | int | — | — | non | Taille maximale d'un envoi de fichier, en Mo (défaut 100). |
| `EGEN_APPROVALS` | bool | — | — | non | `true` : approbation aussi sans authentification (toujours active en production et pour les connecteurs). |
| `EGEN_APPROVAL_CLASSES` | str | — | — | non | `write` : exiger aussi une approbation pour les écritures (les actions destructives l'exigent toujours). |
| `EGEN_APPROVAL_TOOLS` | str | — | — | non | Noms d'outils exigeant en plus une approbation. |
| `EGEN_APPROVAL_TIMEOUT_SECONDS` | int | — | — | non | Délai de réponse avant refus (défaut 900). |
| `EGEN_CONNECTOR_HEALTH_SECONDS` | int | — | — | non | Période de surveillance des connecteurs, en secondes (défaut 30). |
| `EGEN_DRY_RUN_UNSUPPORTED` | choice (block, simulate) | — | — | non | En simulation, outil sans simulation : `block` (défaut) ou `simulate` (réponse factice, rien n'est envoyé). |
| `EGEN_MCP_HTTP_CONFIG` | str | — | — | non | Fichier JSON des serveurs MCP distants (voir `operations/mcp-distant.md`). |
| `EGEN_EGRESS_ALLOW` | str | — | — | non | Destinations internes autorisées aux outils : `hôte[:port]`, `*.domaine`, plages CIDR, séparées par des virgules. |
| `EGEN_EGRESS_PUBLIC` | bool | — | — | non | `false` : aucune sortie publique pour les outils (défaut `true`). |
| `EGEN_EGRESS_PUBLIC_PORTS` | str | — | — | non | Ports admis vers des destinations publiques (défaut `80,443,8080,8443`). |
| `EGEN_CORS_ORIGINS` | str | — | — | non | Origines web admises, séparées par des virgules. Vide : outils de développement en `development`, aucune ailleurs. |
| `EGEN_OIDC_ISSUER` | str | — | — | non | Émetteur attendu des jetons OIDC. |
| `EGEN_OIDC_AUDIENCE` | str | — | — | non | Audience attendue des jetons OIDC. |
| `EGEN_OIDC_JWKS_URL` | str | — | — | non | Adresse des clés publiques de signature (JWKS). |
| `EGEN_OIDC_ALGORITHMS` | str | — | — | non | Algorithmes de signature acceptés, séparés par des virgules (défaut `RS256`). |
| `EGEN_SECRETS_FROM_FILE` | str | — | — | non | Interne : écrite par la plateforme (noms des secrets lus depuis `*_FILE`). Ne pas la définir. |
| `EGEN_STRICT_STARTUP` | bool | — | — | non | Refuse de démarrer si la base, les points de sauvegarde, les travailleurs ou le planificateur n'initialisent pas. Défaut : vrai en staging et production, faux sinon. |

Total : 89 variables.
