# Sorties réseau des outils (T4.7)

## Règle
| Destination | Décision |
|---|---|
| adresse publique, port `80`, `443`, `8080` ou `8443` | autorisée (sauf `EGEN_EGRESS_PUBLIC=false`) |
| adresse privée, locale ou réservée | refusée, sauf inscrite dans `EGEN_EGRESS_ALLOW` |
| lien local (métadonnées d'hébergeur), multidiffusion, adresse nulle | refusée, sauf adresse exacte inscrite |

La décision porte sur l'adresse **résolue**, à chaque connexion (redirections et changement de réponse DNS compris).

`EGEN_EGRESS_ALLOW` : `crm.interne:443,*.services.interne,10.20.0.0/16:5432,[fd00::1]:80`. Sans port : tous les ports. Une entrée invalide empêche le démarrage en production. `EGEN_EGRESS_PUBLIC_PORTS` : remplace la liste des ports publics.

## Ce qui est couvert
`http_request`, `web_fetch`, `web_search`, outils personnalisés (webhook, Slack, Discord, WordPress, images, vidéo), génération et téléchargement d'images, images des documents exportés, images jointes par adresse, connexions des outils PostgreSQL, MySQL et MongoDB.

**Changement de comportement :** un outil qui visait un service interne ou `localhost` est refusé tant que la destination n'est pas inscrite. Les variables de proxy du système sont ignorées (réseau avec proxy obligatoire : non pris en charge).

## Non couvert
- Appels aux fournisseurs de modèles (bibliothèques OpenAI, Anthropic…) et serveurs de modèles locaux : adresses fixées par un administrateur.
- Serveurs MCP : seul le mode `stdio` existe ; ce sont des processus libres de leur réseau (T4.8).
- Bases de données : le pilote résout le nom une seconde fois (pas d'épinglage).
- Code exporté par la plateforme.
- Un pare-feu ou des règles réseau restent nécessaires comme seconde barrière.
