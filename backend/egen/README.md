# backend/egen — code propre à EGEN Agent Studio

Ici : ports, adaptateurs, API `/v1`, outbox, registre de connecteurs, rôles de processus, etc.
Règles : voir [CONTRIBUTING-EGEN.md](../../CONTRIBUTING-EGEN.md) et [l'architecture cible](../../docs/egen/02-ARCHITECTURE-CIBLE.md).

- Tests dans `backend/tests/egen/`.
- Un fichier de ce dossier ne modifie jamais un fichier issu de LangConfig, sauf par un point de branchement minimal (noté dans `docs/egen/rapports/modifications-amont.md`).
