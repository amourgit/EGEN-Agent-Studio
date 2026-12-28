# Serveurs MCP distants (T5.11)

## Déclarer un serveur
Fichier JSON désigné par `EGEN_MCP_HTTP_CONFIG` :
```json
{"servers": [{
  "id": "crm",
  "url": "https://crm.interne/mcp",
  "headers": {"Authorization": {"secret": "MCP_SECRET_1", "prefix": "Bearer "}},
  "timeout": 30,
  "concurrency": 8,
  "risk": {"chercher_client": "read", "creer_client": "write"}
}]}
```
- Les secrets portent un nom `MCP_SECRET_*`, fournis par variable ou par `MCP_SECRET_*_FILE` (Compose transmet `MCP_SECRET_1_FILE` et `MCP_SECRET_2_FILE`).
- Un service interne doit aussi figurer dans `EGEN_EGRESS_ALLOW` (`crm.interne:443`).
- `https` est obligatoire en préproduction et production.
- `risk` fixe le droit exigé : `read`, `write`, `destructive` (→ `admin`). **Non déclaré : `destructive`.** Un outil `destructive` est chargé mais **toujours bloqué** (quel que soit le jeton) tant que l'approbation humaine (T4.6) n'existe pas : déclarer `read` ou `write` les outils qui doivent servir.

## Donner l'outil à un agent
Ajouter `mcp__crm__chercher_client` à la liste `native_tools` (ou `mcp_tools`) de l'agent. L'interface ne propose pas encore ces outils dans ses listes.

## Comportement
Une session par appel ; échéance globale ; **aucune relance automatique** (après un échec, l'action a pu avoir lieu). Un serveur indisponible au chargement : l'agent démarre sans l'outil, avec une erreur au journal. Liste des outils gardée 60 s ; un changement de schéma est journalisé. Résultats tronqués à 100 000 caractères ; contenus non textuels omis. Une configuration invalide est refusée en entier.
