# Registre des connecteurs (T6.2)

Un connecteur suit le [contrat v1](../connecteurs/contrat-v1.md). **Ajouter un connecteur ne demande aucune modification du code.**

## Commandes (depuis `backend/`, ou `docker compose ... exec api`)
```
python -m egen.connectors register annuaire.json [--enable]
python -m egen.connectors list
python -m egen.connectors enable annuaire [1.2.0]    # activer ou revenir à une version
python -m egen.connectors disable annuaire
```

## API (portées `connectors:read`, `connectors:write`)
`GET` et `POST /v1/connectors`, `PATCH /v1/connectors/{id}` (`{"enabled": …, "version": …}`), `GET /v1/connectors/{id}/health`.

## Règles
- Une version enregistrée ne change jamais ; la nouvelle doit être plus haute. Retirer un outil, rendre un paramètre obligatoire ou élever un risque impose une version majeure.
- Une seule version active par connecteur. Un connecteur est **inactif** à l'enregistrement, sauf demande.
- Désactivé ou remplacé : les agents perdent ses outils, y compris ceux déjà chargés.
- Seuls les outils du manifeste sont exposés ; les outils `destructive` sont bloqués (T4.6).

Secret : définir `MCP_SECRET_*` (ou `_FILE`) pour le processus `api` et `worker`. Hôte interne : l'ajouter à `EGEN_EGRESS_ALLOW`.
