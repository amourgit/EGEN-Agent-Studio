# deploy/compose — plateforme sur un serveur

## Installation depuis un poste vierge (Docker et Compose v2)
```
deploy/compose/init.sh                                        # construit l'image et crée les secrets
docker compose -f deploy/compose/compose.yml up -d --wait     # base, migration, rôles, interface
```
Interface : <http://127.0.0.1:8080>. Elle demande un jeton d'accès, à créer une fois :
```
docker compose -f deploy/compose/compose.yml exec api python -m egen.identity create --name moi --scopes admin
```

Services : `postgres` → `migrate` (s'exécute puis s'arrête) → `api`, `worker`, `scheduler` → `frontend`. Le service `delivery` du plan n'existe pas avant T5.7.

## Profils
Ajouter `--profile <nom>` à la commande `up`.

| Profil | Services | Limite actuelle |
|---|---|---|
| `redis` | Redis avec mot de passe | aucun usage par l'application avant P3 et P5 |
| `local-models` | Ollama | télécharger un modèle : `docker compose -f deploy/compose/compose.yml exec ollama ollama pull <modèle>`, puis déclarer `http://ollama:11434` dans l'application |
| `observability` | Prometheus, Grafana (<http://127.0.0.1:3000>, `admin`, mot de passe dans `secrets/grafana_password`), Loki | pas encore de métriques ni de collecte des journaux de l'application (T8.1, T8.6) |
| `proxy` | Caddy, <https://localhost:8443> | certificat d'une autorité locale |

## Exposition
Tous les ports sont liés à `127.0.0.1`. Ne pas les ouvrir avant l'authentification (T4.1 à T4.3) : voir [05-SECURITE.md](../../docs/egen/05-SECURITE.md). Pour un accès distant, utiliser un tunnel SSH.

## Exploitation
- Mise à jour : sauvegarder, `docker compose ... down`, installer la nouvelle version, `up -d --build --wait` (voir [migrations.md](../../docs/egen/operations/migrations.md)).
- `down` conserve les données ; `down -v` les **détruit**.
- Secrets : [secrets.md](../../docs/egen/operations/secrets.md). Le mot de passe PostgreSQL n'est lu qu'à la création de la base.

## Sauvegarde
`deploy/compose/backup.sh`, puis `deploy/compose/restore.sh <dossier> --yes` : voir [sauvegarde-restauration.md](../../docs/egen/operations/sauvegarde-restauration.md).

## Vérification
`scripts/egen/check_compose.sh` (aussi dans le workflow `EGEN images`).
