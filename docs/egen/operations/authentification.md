# Authentification (T4.1)

> **État : la vérification d'identité existe, les routes ne sont pas encore protégées** (T4.3). La règle d'exposition de [05-SECURITE.md](../05-SECURITE.md) reste entière.

## Modes (`EGEN_AUTH_MODE`)
| Valeur | Jetons acceptés |
|---|---|
| `tokens` | jetons de service `egen_…` |
| `oidc` | jetons JWT d'un fournisseur d'identité |
| `tokens+oidc` | les deux (le préfixe `egen_` choisit) |
| `none` | aucun contrôle ; **uniquement** avec `ENVIRONMENT=development` |

## Jetons de service
Depuis `backend/`, après `migrate` :
```
python -m egen.identity create --name ci --scopes admin --ttl-days 90
python -m egen.identity list
python -m egen.identity rotate <id> --overlap-hours 24
python -m egen.identity revoke <id>
```
Le jeton est affiché **une seule fois**. La base n'en conserve que l'empreinte SHA-256. Durée : 1 à 365 jours. Une révocation prend effet à la requête suivante.

## OIDC
`EGEN_OIDC_ISSUER`, `EGEN_OIDC_AUDIENCE`, `EGEN_OIDC_JWKS_URL` (obligatoires), `EGEN_OIDC_ALGORITHMS` (défaut `RS256`). Seules les signatures à clé publique sont admises (ni `none`, ni HMAC). `exp`, `iss`, `aud` et `sub` sont exigés ; tolérance d'horloge de 30 s. Si les clés sont injoignables, l'accès est **refusé**.

Les portées sont lues dans `scope` ou `scp`. Leur effet sera défini par T4.4.

## Démarrage sécurisé (T4.2)
| `ENVIRONMENT` | `EGEN_AUTH_MODE` admis | Sinon |
|---|---|---|
| `development` | tous ; absent ou `none` : avertissement fort | — |
| `staging`, `production` | `tokens`, `oidc`, `tokens+oidc` (OIDC complet, clés en `https`) | **démarrage refusé**, même avec `EGEN_STRICT_STARTUP=false` |

`EGEN_CORS_ORIGINS` : origines de navigateur admises (`https://app.exemple.org,…`), jamais `*`. Vide : outils de développement en `development`, aucune ailleurs. L'interface Compose n'en a pas besoin (même origine).

L'installation Compose utilise `tokens` par défaut.
