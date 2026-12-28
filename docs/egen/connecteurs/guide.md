# Écrire un connecteur

Deux exemples conformes, vérifiés à chaque changement : [Python](../../../examples/connector-reference/) et [Java / Quarkus](../../../examples/connector-quarkus/).

## 1. Qui fait quoi
```
agent → plateforme (droits, secrets, enveloppe, pannes) → MCP/HTTP → votre connecteur → votre application
```
Le connecteur traduit une demande en action dans votre application. Il vérifie lui-même les droits de l'acteur.

## 2. Étapes
1. Copier `examples/connector-reference/` (`connector.py`, `manifest.json`, `verify.json`).
2. Décrire chaque outil dans `manifest.json` : schéma d'entrée, risque, idempotence, simulation ([contrat](contrat-v1.md)).
3. Implémenter chaque outil et `/health`. Répondre par l'enveloppe `status` / `data` ou `status` / `error`.
4. Honorer `X-Egen-Dry-Run`, `X-Egen-Deadline`, `Idempotency-Key` (stockage **durable** en production).
5. Vérifier, **contre un environnement d'essai** (les écritures sont réelles) :
```
cd backend
export MCP_SECRET_REFERENCE=<secret du connecteur> EGEN_EGRESS_ALLOW=127.0.0.1:9000
python -m egen.connectors verify ../examples/connector-reference/manifest.json --samples ../examples/connector-reference/verify.json
```
Code de sortie 0 : toutes les règles respectées.
6. Enregistrer : `python -m egen.connectors register manifest.json --enable`, puis donner `mcp__<id>__<outil>` à un agent.

## 3. Depuis une application Django
Le connecteur peut être un **petit service séparé** (celui de référence) qui appelle l'API REST de l'application Django avec un compte technique aux droits limités. Transmettre `X-Egen-Actor` pour que l'application applique les droits de la personne. Ne pas donner au connecteur un accès direct à la base.

## 4. Surveillance
La plateforme interroge `/health` et la liste des outils toutes les 30 s (`EGEN_CONNECTOR_HEALTH_SECONDS`). États : `healthy`, `degraded` (outil annoncé absent), `unhealthy`. Chaque changement est journalisé comme événement `connector.health_changed` (envoi vers l'extérieur : avec les webhooks sortants, différés ; métriques : T8.1). La surveillance tourne dans le rôle `scheduler`.

## 5. Erreurs fréquentes
| Symptôme | Cause probable |
|---|---|
| `unavailable` | hôte absent de `EGEN_EGRESS_ALLOW`, secret faux, service arrêté |
| `invalid_response` | réponse hors schéma |
| `dry_run_unsupported` | outil d'écriture sans simulation |
| outil bloqué | risque `destructive` (approbation humaine non disponible) |
| `major_version_required` | rupture de compatibilité sans version majeure |
