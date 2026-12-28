# Contrat de connecteur, version 1 (`egen.connector/v1`)

Un **connecteur** est un service qui expose des actions d'une application (annuaire, CRM…) aux agents. Il parle **MCP par HTTP**. Respecter ce contrat suffit pour le brancher sans modifier la plateforme.

> **État :** contrat spécifié. Le registre (T6.2), l'enveloppe (T6.3), la résilience (T6.4), la simulation (T6.5) et la vérification de conformité (T6.6) restent à construire. **Revue par le responsable : en attente.**

## 1. Manifeste
Schéma : [manifeste-v1.schema.json](../../../backend/egen/connectors/schemas/manifeste-v1.schema.json). Exemple : [annuaire.json](exemples/annuaire.json).

- Nom vu par le modèle : `mcp__<id>__<nom>` (64 caractères au plus ; l'enregistrement refuse un dépassement).
- `secret_ref` nomme un secret `MCP_SECRET_*` ; sa valeur n'apparaît jamais dans le manifeste.
- `https` obligatoire hors développement ; un hôte interne doit figurer dans `EGEN_EGRESS_ALLOW`.
- Version SemVer : retirer un outil, rendre un paramètre obligatoire ou élever un risque impose une version majeure. Un manifeste d'une version donnée ne change jamais.

## 2. Ce que le connecteur reçoit (en-têtes HTTP de chaque appel)
| En-tête | Valeur | Obligation du connecteur |
|---|---|---|
| `Authorization` | `Bearer <secret>` | refuser tout autre appel (`401`) |
| `traceparent` | norme W3C | journaliser avec cet identifiant |
| `Idempotency-Key` | une par action logique, identique à chaque relance | si `idempotent: true` : ne pas refaire l'effet, renvoyer le même résultat (conserver les clés 24 h au moins) |
| `X-Egen-Run-Id` | identifiant d'exécution | journaliser |
| `X-Egen-Actor`, `X-Egen-Scope` | qui agit, dans quel périmètre (textes opaques) | appliquer ses propres droits |
| `X-Egen-Dry-Run` | `true` ou `false` | si `true` : **ne rien modifier**, décrire l'effet |
| `X-Egen-Deadline` | date et heure limite (RFC 3339, UTC) | abandonner après |

## 3. Ce que le connecteur répond
Le résultat MCP contient **un seul bloc texte** : un objet JSON conforme à [reponse-v1.schema.json](../../../backend/egen/connectors/schemas/reponse-v1.schema.json).
```json
{"status": "ok", "data": {"personnes": []}, "next_cursor": null}
{"status": "error", "error": {"code": "not_found", "message": "Fiche absente", "category": "client", "retryable": false}}
```
`message` est destiné à l'agent : sans secret, sans trace technique. Une réponse non conforme est traitée comme une erreur `server` non relançable.

**Pagination :** un outil qui renvoie des listes accepte `cursor` et répond `next_cursor` (`null` : fin). **Limites :** réponse de 100 000 caractères au plus ; respecter `rate_limit` annoncé, sinon répondre `rate_limited`.

## 4. Santé
`GET <health>` : `200` et `{"status": "healthy", "version": "<version du manifeste>"}` ; tout autre résultat vaut `unhealthy`. Sans authentification, sans donnée sensible, réponse en moins de 5 s.

## 5. Ce que la plateforme fait
| Risque | Droit exigé | Comportement |
|---|---|---|
| `read` | `read` | exécuté |
| `write` | `write` | exécuté |
| `destructive` | `admin` | **bloqué** tant que l'approbation humaine (T4.6) n'existe pas |

Relance automatique **uniquement** si l'outil est `idempotent: true` **et** l'erreur `retryable: true`. Un délai dépassé sur un outil non idempotent est rapporté comme « effet inconnu ». En simulation, un outil sans `supports_dry_run` n'est pas appelé. Échéance, disjoncteur et concurrence : T6.4.

## 6. Devoirs du connecteur
Honorer ce qu'il annonce (`idempotent`, `supports_dry_run`, échéance) ; ne jamais renvoyer de secret ; vérifier lui-même les droits : la plateforme n'est pas la seule barrière. Le contenu renvoyé est lu par un modèle : ne pas y recopier sans filtrage des textes saisis par des tiers.
