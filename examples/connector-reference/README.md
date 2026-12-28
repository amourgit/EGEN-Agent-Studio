# Connecteur de référence

Un carnet de fiches en mémoire qui respecte le [contrat v1](../../docs/egen/connecteurs/contrat-v1.md). Fichiers : `connector.py`, `manifest.json`.

```
REFERENCE_TOKEN=un-secret python connector.py --port 9000
# côté plateforme (depuis backend/)
export MCP_SECRET_REFERENCE=un-secret EGEN_EGRESS_ALLOW=127.0.0.1:9000
python -m egen.connectors register ../examples/connector-reference/manifest.json --enable
```
Puis ajouter `mcp__reference__list_items` aux outils d'un agent. Données et clés d'idempotence sont perdues à l'arrêt : un vrai connecteur les conserve.
