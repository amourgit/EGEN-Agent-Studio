# Durcissement des outils (T4.8)

## Expressions de workflow
`eval` est remplacé par un évaluateur à liste blanche. Admis : `state`, `iteration`, comparaisons, `and`/`or`/`not`, calcul (sans `**` ni répétition de texte), indices et tranches, `len str int float bool list dict abs min max sum`, méthodes `get keys values items lower upper strip startswith endswith split count find index`, attributs `content type name`. 500 caractères au plus. **Changement :** compréhensions (`[x for x in …]`), `lambda`, `format`, f-strings et autres attributs sont refusés ; la condition vaut alors « échec », comme une erreur d'évaluation.

## Profils
| | `development` | `staging`, `production` |
|---|---|---|
| Lecture de fichiers (`read_file`, `ls`, `glob`, `grep`) | libre sans authentification, confinée sinon | confinée à `backend/outputs` |
| Serveurs MCP | actifs | **désactivés** sauf `EGEN_RISKY_TOOLS=mcp` |
| Harnais Codex | selon le réglage hérité | **désactivé** sauf `EGEN_RISKY_TOOLS=codex` |

Chaque activation explicite est journalisée. `EGEN_TOOLS_ALLOWED_PATHS` ajoute des dossiers lisibles ; `EGEN_TOOLS_CONFINE` force ou désactive le confinement.

## Serveurs MCP
Exécutables admis : `npx, node, uvx, python, python3` (`EGEN_MCP_ALLOWED_COMMANDS`). Le processus ne reçoit que des variables neutres (`PATH`, `HOME`…) et celles de sa configuration : **aucun secret de la plateforme**. Limites : pas de vidage mémoire, 1024 descripteurs, fichiers de 1 Gio.

## Bases de données
Les valeurs des gabarits sont des **paramètres liés** ; un paramètre ne peut plus désigner une table ou une colonne. `read_only` ouvre une transaction en lecture seule. Employer en plus un **compte de base en lecture seule** : c'est la seule barrière contre les fonctions privilégiées.

## Limites connues
- Le confinement est global : la séparation par projet attend T4.5.
- `EGEN_MCP_ALLOWED_COMMANDS` filtre le programme, pas ses arguments : un serveur MCP (`npx -y …`) exécute le code du paquet demandé. Versions non figées. Activer MCP, c'est faire confiance à qui le configure (portée `admin`).
- Pas de bac à sable système (conteneur dédié : T7.7).
- Outils MongoDB : le filtre reste construit par substitution de texte.
