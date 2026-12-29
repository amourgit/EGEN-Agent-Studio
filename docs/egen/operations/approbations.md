# Approbation humaine (T4.6)

## Ce qui l'exige
| Action | Approbation |
|---|---|
| destructive, ou outil non classé (MCP local, outil personnalisé) | **toujours**, sans réglage de dispense |
| écriture | si `EGEN_APPROVAL_CLASSES=write` |
| outil cité dans `EGEN_APPROVAL_TOOLS` | toujours |

Active en préproduction et production, dès que l'authentification est activée, et **toujours** pour les connecteurs.

## Déroulé
1. L'agent appelle l'outil ; l'exécution attend.
2. La demande apparaît dans l'interface (en bas à droite), par `GET /v1/approvals?state=pending`, ou `python -m egen.approvals list`.
3. `Approve` ou `Reject` (portée `approvals:resolve` ou `admin`).
4. Approuvée : l'outil s'exécute **une fois**. Refusée ou sans réponse après `EGEN_APPROVAL_TIMEOUT_SECONDS` (900 s) : rien n'est fait.

Les valeurs ressemblant à des secrets sont masquées. Après un redémarrage, une action relancée retrouve sa demande encore en attente ; une approbation déjà utilisée ne resert pas.

## Limites
- L'exécution en attente vit dans le processus : un redémarrage l'interrompt (reprise complète : T7.8).
- Nombre d'attentes simultanées borné par processus (environ le nombre de cœurs) ; au-delà, l'action est refusée.
- Pas de modification des arguments à l'approbation (`edit` : T5.5). La personne qui a lancé peut approuver si son jeton en a le droit.
- Le harnais Codex, lancé par ses routes, n'est pas un outil d'agent : il reste réservé à `admin` et désactivé en production.
