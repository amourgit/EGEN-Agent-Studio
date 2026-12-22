# deploy — déploiement autonome

Tout ce qu'il faut pour installer, exécuter, sauvegarder, mettre à jour et superviser EGEN Agent Studio sans dépendre d'un service extérieur. Spécification : [04-DEPLOIEMENT-ET-EXPLOITATION.md](../docs/egen/04-DEPLOIEMENT-ET-EXPLOITATION.md). Tâches : phase P2 du [plan de travail](../docs/egen/07-PLAN-DE-TRAVAIL.md).

| Dossier | Contenu | Tâche | État |
|---|---|---|---|
| [`docker/`](docker/README.md) | Définitions des images (backend, interface) | T2.2, T2.3 | à venir |
| [`compose/`](compose/README.md) | Fichiers Docker Compose et profils (`redis`, `local-models`, `observability`, `proxy`) | T2.4 | à venir |
| [`kubernetes/`](kubernetes/README.md) | Chart ou manifestes Kubernetes | T2.13 | à venir |
| [`observability/`](observability/README.md) | Tableaux de bord et règles d'alerte | T8.6 | à venir |
| [`scripts/`](scripts/README.md) | Installation, sauvegarde, restauration, export hors ligne | T2.9, T2.12 | à venir |

**Règle d'exposition :** aucune instance accessible par un réseau avant la fin de l'authentification de toutes les routes et du remplacement des `eval` d'expressions de workflow (voir [05-SECURITE.md](../docs/egen/05-SECURITE.md)).
