# deploy/docker

Images de conteneurs. Prévu :
- `backend.Dockerfile` (T2.2) : un seul code, rôle choisi par `EGEN_ROLE`, installation **uniquement** depuis `backend/requirements.lock.txt`, utilisateur non-root, modèle d'embeddings embarqué (constat F3).
- `web.Dockerfile` (T2.3) : interface compilée, adresse d'API injectée **à l'exécution**.

## Image backend
Construction (racine du dépôt) : `docker build -f deploy/docker/backend.Dockerfile -t egen-backend .`

| Argument | Défaut | Effet |
|---|---|---|
| `INSTALL_BROWSER` | `false` | ajoute Chromium (outils de navigation) |
| `INCLUDE_EMBEDDINGS` | `true` | embarque le modèle d'embeddings ; avec `false`, passer aussi `HF_HUB_OFFLINE=0` et monter un volume sur `/opt/models` |
| `PYTHON_IMAGE` | `python:3.12-slim@sha256:…` | image de base, figée par empreinte |

Rôle : dernier argument (`all` par défaut, `api`, `worker`, `scheduler`, `migrate`). L'image est utilisable avec `--read-only` ; volumes : `/app/data`, `/app/backend/outputs`, `/app/backend/storage`, `/tmp`. Les fichiers de secrets doivent être lisibles par l'utilisateur `10001`.

**Règle d'exposition** ([05-SECURITE.md](../../docs/egen/05-SECURITE.md)) : sans authentification (T4.1 à T4.3), ne publier le port que sur `127.0.0.1` (`-p 127.0.0.1:8780:8780`).

Vérification : `scripts/egen/check_image.sh egen-backend` (aussi exécutée par le workflow `EGEN images`).

## Image de l'interface
`docker build -f deploy/docker/web.Dockerfile -t egen-web .`

| Variable (au démarrage) | Défaut | Rôle |
|---|---|---|
| `EGEN_API_UPSTREAM` | **obligatoire** | adresse du backend, `http(s)://hôte[:port]`, relayée pour `/api`, `/v1` et `/health` |
| `PORT` | `8080` | port d'écoute |
| `EGEN_WEB_MAX_BODY` | `100m` | taille maximale d'un envoi |
| `EGEN_WEB_TRUSTED_PROXY` | — | adresse IPv4 du proxy placé devant : lui seul fixe l'adresse et le protocole du client |

Utilisateur non-root, utilisable avec `--read-only`. Un nom d'hôte est résolu par le DNS du conteneur (`/etc/hosts` n'est pas consulté). Exemple : `docker run --read-only -p 127.0.0.1:8080:8080 -e EGEN_API_UPSTREAM=http://api:8780 egen-web`.

Vérification : `python scripts/egen/check_web.py --image egen-web`.
