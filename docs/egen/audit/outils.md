# Audit des outils et des intégrations (T1.5)

| | |
|---|---|
| **Date** | 20 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Lecture de `tools/native_tools.py`, `tools/public_http.py`, `core/tools/` (fabrique, gabarits), `services/mcp_manager.py`, `schemas/mcp_tools.py`, vérification des paquets MCP sur le registre npm, recherche d'usages |
| **Objet** | Dresser la liste des outils avec leur **effet** (base de T4.6 : classes de risque) et trancher l'usage de la protection réseau `public_http` |
| **Classes de risque** | `read` (lit seulement), `write` (modifie ou envoie quelque chose, réversible ou limité), `destructive` (difficile ou impossible à annuler, ou exécute du code), `aucune` (aucun effet externe). Voir [03-INTERFACES-EXTERNES.md](../03-INTERFACES-EXTERNES.md) §7.5. |

## 1. Les sources d'outils

| Source | Contenu | Exposition par défaut |
|---|---|---|
| **Outils natifs** (`tools/native_tools.py`) | 21 fonctions : web, fichiers, calcul, mémoire, image, HTTP, plateforme, Codex | Choisis par agent ; les modèles d'agents livrés (`core/agents/templates_specialized.py`) activent `read_file`, `write_file`, `ls`, `edit_file`, `glob`, `grep`, `memory_store`, `reasoning_chain` |
| **Outils de l'agent profond** | Système de fichiers virtuel (`write_file`, `edit_file`…), liste de tâches, délégation `task` (bibliothèque Deep Agents) | Toujours présents dans un agent profond |
| **Serveurs MCP intégrés** (`schemas/mcp_tools.py`) | 19 définitions à l'origine (13 après T1.11), dont 9 **actives par défaut** (chargement différé) : `filesystem`, `puppeteer`, `chrome_devtools`, `sequential_thinking`, `memory`, `github` et 3 autres | Lancées par `npx -y` à la première utilisation |
| **Outils personnalisés** (`core/tools/templates.py`, `factory.py`) | 16 gabarits : notifications Slack et Discord, CMS WordPress, publication Twitter, webhook générique, génération d'images et de vidéos, PostgreSQL, MySQL, transformation JSON… | Créés par l'utilisateur, secrets chiffrés en base |
| **Outils de plateforme** | `langconfig_*` (brouillons Hermes), `codex_*` | Approbation forcée pour 2 d'entre eux |

## 2. Classes de risque proposées (base de T4.6)

### 2.1 Outils natifs

| Outil | Effet constaté | Classe proposée | Remarque |
|---|---|---|---|
| `web_search` | Requête vers DuckDuckGo (page HTML) avec repli sur Yahoo | `read` | Extraction de pages HTML : fragile ; impossible hors ligne ; ne passe pas par `public_http` (adresses fixes) |
| `web_fetch` | `GET` d'une URL | `read` | **Passe par `public_http`** : adresses privées refusées, redirections revalidées |
| `read_file` | Lit **n'importe quel fichier** lisible par le processus (`Path(...).resolve()` sans confinement) | `read` — **critique** | Un agent détourné peut lire `.env`, clés, configuration (menace M6) |
| `ls`, `glob`, `grep` | Idem : parcours et recherche **sans confinement** | `read` — **critique** | Idem |
| `memory_store` | **Ne stocke rien** : journalise puis répond « Stored memory » (`TODO`) | `aucune` | **Trompeur** : l'agent croit avoir mémorisé |
| `memory_recall` | Répond « Not yet implemented » | `aucune` | Stub |
| `reasoning_chain` | Renvoie un canevas de raisonnement en texte (ne raisonne pas) | `aucune` | |
| `calculator` | Évaluateur arithmétique par arbre syntaxique (liste blanche d'opérateurs, aucun nom ni appel) | `aucune` | Sûr contre l'exécution de code ; mais `**` sans borne permet un calcul géant (**déni de service**) |
| `task` | Délègue à un sous-agent | `aucune` en soi | Effets = ceux du sous-agent |
| `generate_image` | Appel à l'API d'images d'OpenAI (clé), coût | `write` | Dépense d'argent ; envoie le texte de la consigne à un tiers |
| `get_current_time` | Lit l'horloge | `aucune` | |
| `http_request` | Requête HTTP **avec méthode libre** (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD`), en-têtes et corps libres | **selon la méthode** : `GET`/`HEAD` → `read` ; `POST`/`PUT`/`PATCH` → `write` ; `DELETE` → `destructive` | **Passe par `public_http`** (voir §3) |
| `langconfig_search` | Recherche lexicale dans la plateforme | `read` | Index en mémoire |
| `langconfig_validate_workflow` | Valide un workflow | `read` | |
| `langconfig_create_draft` | Écrit un brouillon (Hermes) | `write` | Réversible |
| `langconfig_apply_draft` | Applique le brouillon : crée ou modifie workflow, agent, outil, planning, déclencheur | `write` | **Approbation déjà forcée** (`MANDATORY_APPROVAL_TOOLS`) |
| `langconfig_export_workflow` | Exporte un workflow | `read` | |
| `codex_run_task` | Lance une CLI locale qui peut modifier des fichiers | `destructive` | **Approbation déjà forcée** ; harnais expérimental |
| `codex_get_status` | Lit un état | `read` | |

### 2.2 Outils de l'agent profond
| Outil | Classe | Remarque |
|---|---|---|
| `write_file`, `edit_file` | `write` | Portée = backend de fichiers configuré (état virtuel, magasin, système de fichiers réel selon la configuration) ; à vérifier par agent en T4.8 |
| liste de tâches (`write_todos`) | `aucune` | |
| `task` | voir ci-dessus | |

### 2.3 Gabarits d'outils personnalisés
| Gabarit | Classe | Remarque |
|---|---|---|
| `notification_slack`, `notification_discord` | `write` | Message envoyé à des personnes |
| `cms_wordpress` | `write` | Publie du contenu |
| `social_twitter` | `destructive` | Publication publique **non annulable** en pratique |
| `api_webhook` | `write` | |
| `image_*`, `video_*` (OpenAI, Gemini) | `write` | Coûts |
| `database_postgres` (gabarit) et constructeur MySQL de la fabrique | `destructive` tant que la protection n'est pas corrigée | **Injection SQL** : la requête est construite par `query_template.format(**kwargs)` avec les paramètres fournis par l'agent ; le mode « lecture seule » repose sur une **liste de mots interdits** appliquée au texte de la requête (contournable : fonctions comme `pg_read_file`, `COPY … PROGRAM`, `SELECT … INTO`, `SET`, `DO`). La chaîne de connexion est donnée par l'utilisateur et chiffrée. |
| `data_transform_json` | `aucune` | |

### 2.4 Serveurs MCP intégrés (correction de T1.11 : 19 définitions, non 4)

Vérification de chaque paquet sur le registre npm le 21 décembre 2026 :

| Définition | Actif par défaut | Paquet ou commande | Constat | Suite |
|---|---|---|---|---|
| `filesystem` | oui | `@modelcontextprotocol/server-filesystem` (existe), racine `/app` | Lecture et écriture de fichiers du conteneur | à restreindre (T4.8) |
| `puppeteer` | oui | `@modelcontextprotocol/server-puppeteer` (existe) | Pilote un navigateur : sortie réseau libre | désactiver en production (T4.8) |
| `chrome_devtools` | oui | `chrome-devtools-mcp@latest --headless=false` | Version **non figée** ; ouvre un Chrome visible, inutilisable sur un serveur | désactiver en production (T4.8) |
| `sequential_thinking`, `memory` | oui | paquets officiels (existent) | Sans effet externe notable | conserver |
| `github` | oui | `@modelcontextprotocol/server-github` (existe) | Exige un jeton ; sortie vers GitHub | classe `write` |
| `database`, `brave_search`, `slack`, `google_drive`, `everart`, `gitlab`, `atlassian` | non | paquets existants (`gitlab` et `atlassian` via `mcp-remote`) | Exemples à activer par l'utilisateur | conserver (exemples) |
| `git`, `web`, `code_execution`, `time` | oui, oui, non, oui | `@modelcontextprotocol/server-{git,fetch,execution,time}` | **Paquets inexistants** (404) : ne pouvaient pas démarrer | **retirés par T1.11** |
| `test_runner`, `static_analyzer` | oui | `python /app/mcp-servers/.../server.py` | **Scripts absents du dépôt** : ne pouvaient pas démarrer | **retirés par T1.11** |

Toutes les définitions restantes sont lancées par `npx -y` : téléchargement depuis Internet à l'exécution et sans version figée (impossible hors ligne, risque de chaîne d'approvisionnement) ; ADR-015 les remplace par le transport HTTP pour la production.

## 3. Décision sur `public_http` (T1.5)

`tools/public_http.py` fournit un client HTTP « public seulement » : l'adresse résolue doit être globale (`is_global`), la connexion est **épinglée** sur l'adresse validée, les redirections sont revalidées, les variables d'environnement de proxy sont ignorées.

**Usage constaté :** utilisé par `web_fetch` et `http_request` (via `_get_http_client`, lignes 344 et 1595 de `native_tools.py`). Il n'est **pas** utilisé par les gabarits d'outils personnalisés (Slack, WordPress, webhook, bases de données…), par `web_search`, `generate_image`, ni par le gestionnaire MCP.

**Décision :**
1. **Le conserver** pour `web_fetch` et `http_request` : c'est la bonne protection contre le détournement vers des services internes (menace M4).
2. **Ne pas l'affaiblir** pour atteindre les connecteurs internes : on le **remplace** par le contrôle de sortie de la tâche T4.7 (liste de destinations autorisées : internes explicitement listées, publiques selon politique) et on y fait passer **tous** les appels sortants, y compris ceux des gabarits d'outils, de MCP en HTTP et des webhooks sortants.
3. Conséquence : un agent ne pourra pas, par `http_request`, atteindre un service interne qui n'est pas dans la liste. Les connecteurs de la couche B passent par le **registre de connecteurs** (T6.2), pas par `http_request`.

## 4. Gestionnaire MCP (`services/mcp_manager.py`)

| Constat | Détail | Tâche |
|---|---|---|
| **Seul transport : processus local** | La définition d'un serveur (`MCPServerConfig`) ne contient qu'une **commande** (liste de chaînes) et des variables d'environnement ; aucun champ d'adresse ni d'authentification | T5.11 |
| **Téléchargement à l'exécution** | Les 4 définitions intégrées utilisent `npx -y <paquet>` : installation depuis Internet **à la première utilisation**, sans version figée (risque de chaîne d'approvisionnement, impossible hors ligne) | T4.8, T2.12 |
| Définitions inutilisables | 6 des 19 définitions intégrées ne pouvaient pas démarrer (4 paquets inexistants, 2 scripts absents) ; retirées en T1.11 | T1.11 |
| Chargement différé | Les serveurs sont enregistrés au démarrage et lancés à la demande, avec vérification de santé | à conserver |
| `fastapi-mcp` | Dépendance déclarée, **jamais importée** | T5.10 (évaluer), T9.8 |
| Routeur `api/mcp/config.py` | Code mort (importe `api.dependencies`, inexistant ; non monté) | T1.9 |
| Binaire `npx` | Exige Node.js dans l'image du backend | T2.2 |

## 5. Autres constats

| # | Constat | Gravité | Tâche |
|---|---|---|---|
| O-1 | `read_file`, `ls`, `glob`, `grep` lisent tout le système de fichiers du serveur et font partie des outils activés par les modèles d'agents livrés | **Critique** | T4.8 (confinement à l'espace de travail de l'acteur), T7.10 |
| O-2 | Gabarit `database_postgres` et constructeur MySQL de la fabrique : injection SQL, lecture seule non fiable | **Haute** | T4.8, T4.6 |
| O-3 | `memory_store` annonce un stockage qui n'a pas lieu | Moyenne | T7.4 (retirer ou brancher) |
| O-4 | `http_request` accepte `DELETE` et les corps libres sans approbation | Moyenne | T4.6 |
| O-5 | `calculator` : exposant non borné | Faible | T4.8 |
| O-6 | Les gabarits d'outils et `generate_image` appellent Internet sans passer par `public_http` ni contrôle de destination | Moyenne | T4.7 |
| O-7 | Les gabarits stockent des clés (Slack, Discord, WordPress, Twitter, bases) chiffrées en base avec `APP_ENCRYPTION_KEY` ; la rotation n'existe pas | Moyenne | T4.9 |
| O-8 | 6 définitions de serveurs MCP intégrés sur 19 étaient inutilisables ; 9 sont actives par défaut dont deux (`puppeteer`, `chrome_devtools`) inadaptées à un serveur | Moyenne | T1.11, T4.8 |

## 6. Ce que cet audit change dans le plan
- **T4.6** : registre des classes de risque initialisé par le §2 de ce document ; règle spéciale pour `http_request` (classe selon la méthode).
- **T4.7** : doit couvrir **tous** les appels sortants (gabarits, MCP HTTP, webhooks, `generate_image`), pas seulement `web_fetch` et `http_request`.
- **T4.8** : ajouter le confinement de `read_file`, `ls`, `glob`, `grep`, la correction des gabarits SQL, le plafond de `calculator`.
- **T7.4** et **T7.10** : retirer ou brancher `memory_store` / `memory_recall` ; les modèles d'agents livrés n'activent plus `read_file` et consorts sans confinement.
- **T2.2** : décision sur Node.js dans l'image (nécessaire à `npx`) ou retrait des serveurs MCP par `npx` (ADR-015 : en production, les connecteurs sont atteints par HTTP).

## 7. Limites de cet audit
- Les 16 gabarits ont été classés d'après leur description et leur nom ; seuls les gabarits PostgreSQL, MySQL et l'usage réseau ont été lus en profondeur.
- Aucun outil n'a été exécuté contre un service réel (pas d'accès Internet ni de service tiers).
- Le comportement des outils d'agent profond selon le backend de fichiers n'a pas été exercé.
