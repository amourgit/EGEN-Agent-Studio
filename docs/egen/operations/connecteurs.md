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
- Seuls les outils du manifeste sont exposés ; les outils `destructive` exigent une [approbation](approbations.md).

Secret : définir `MCP_SECRET_*` (ou `_FILE`) pour le processus `api` et `worker`. Hôte interne : l'ajouter à `EGEN_EGRESS_ALLOW`.

## Appels : enveloppe, pannes, simulation (T6.3 à T6.5)
Chaque appel à un connecteur enregistré porte les en-têtes du [contrat §2](../connecteurs/contrat-v1.md) et sa réponse est vérifiée.

| Situation | Comportement |
|---|---|
| outil **non** idempotent | jamais relancé ; après un délai dépassé, l'agent est averti que l'effet est inconnu |
| outil idempotent, erreur relançable | 3 essais, attente croissante et aléatoire, même clé |
| 5 pannes consécutives d'un connecteur | disjoncteur ouvert 30 s (rien n'est envoyé), puis un essai de reprise |
| `rate_limit` atteint | refus local |
| concurrence | limitée par connecteur (`concurrency`) |

**Simulation :** ajouter l'en-tête `X-Egen-Dry-Run: true` à la requête de lancement (`POST /api/orchestration/execute`). Les lectures sont exécutées ; les écritures sont envoyées en simulation aux outils qui la déclarent, bloquées sinon (`EGEN_DRY_RUN_UNSUPPORTED=simulate` : réponse factice). Les outils ordinaires qui écrivent sont bloqués. L'interface web n'a pas encore de case « simulation ».

**Limites :** disjoncteur et compteurs sont en mémoire, propres à chaque processus. Les exécutions planifiées ou mises en file ne reçoivent pas la simulation.
