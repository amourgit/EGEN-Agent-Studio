# Webhooks entrants (T4.12) et limites HTTP (T4.13)

## Appeler un déclencheur
`POST /api/webhooks/trigger/{id}` avec :
- `X-Webhook-Timestamp` : secondes Unix (écart admis : 5 minutes) ;
- `X-Webhook-Signature` : `sha256=` + HMAC-SHA256, avec le secret du déclencheur, de `<horodatage>.<corps>`.

```
T=$(date +%s); B='{"ticket": 42}'
S=$(printf '%s.%s' "$T" "$B" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}')
curl -X POST "$URL" -H "X-Webhook-Timestamp: $T" -H "X-Webhook-Signature: sha256=$S" -d "$B"
```
**Changement de comportement :** la signature est obligatoire et un horodatage est exigé. GitHub : mettre `"signature_scheme": "github"` dans la configuration du déclencheur. Le même message est refusé une seconde fois (`409`, mémoire de 24 h). `Stripe-Signature` n'est plus accepté.

Le secret est chiffré en base et montré **une seule fois** (création par l'API, ou « Regenerate » dans l'interface). Taille maximale : `EGEN_WEBHOOK_MAX_BYTES` (256 Kio). `allowed_ips` porte sur l'adresse de la connexion ; derrière l'interface, déclarer le proxy de confiance.

## Limites et en-têtes
| Protection | Valeur |
|---|---|
| corps d'une requête | 10 Mo (`EGEN_MAX_BODY_MB`) ; envoi de fichier 100 Mo (`EGEN_MAX_UPLOAD_MB`) |
| API | `nosniff`, `DENY`, `no-referrer`, `no-store`, `default-src 'none'`, HSTS en HTTPS |
| interface | `frame-ancestors 'self'`, `object-src 'none'`, `base-uri 'self'` |

**TLS :** profil `proxy` (autorité locale). Pour un nom public : remplacer les adresses du `Caddyfile` par le nom, retirer `tls internal` et publier les ports 80 et 443 — **seulement** après les essais sur réseau privé.

**Non couvert :** la durée des exécutions (T3.7) ; l'analyse du contenu des fichiers envoyés (le type n'est pas vérifié au-delà de ce que fait le code hérité).
