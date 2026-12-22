# deploy/docker

Images de conteneurs. Prévu :
- `backend.Dockerfile` (T2.2) : un seul code, rôle choisi par `EGEN_ROLE`, installation **uniquement** depuis `backend/requirements.lock.txt`, utilisateur non-root, modèle d'embeddings embarqué (constat F3).
- `web.Dockerfile` (T2.3) : interface compilée, adresse d'API injectée **à l'exécution**.
