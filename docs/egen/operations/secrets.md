# Secrets (T2.7, ADR-025)

## 1. Principe
Toute variable marquée « Secret » dans [variables.md](variables.md) (hors variables du conteneur PostgreSQL, qui gère son propre `POSTGRES_PASSWORD_FILE`) peut être fournie par un fichier : `<NOM>_FILE=/chemin/absolu`.

Règles, valables dans tous les modes :
- chemin **absolu**, fichier ordinaire, texte UTF-8 d'**une seule ligne**, non vide, 64 Kio au plus (le saut de ligne final est ignoré) ;
- définir `<NOM>` **et** `<NOM>_FILE` empêche le démarrage (y compris si `<NOM>` vient du fichier `.env`) ;
- un fichier déclaré mais illisible empêche le démarrage : jamais de repli sur une valeur par défaut ;
- aucun message d'erreur ne contient la valeur d'un secret.

## 2. Installation
Depuis `backend/` :
```
python -m egen.secrets generate --dir /srv/egen/secrets --db-host postgres
```
Fichiers créés (droits `0600`, dossier `0700`, jamais écrasés, valeurs jamais affichées) :

| Fichier | À brancher sur |
|---|---|
| `app_encryption_key` | `APP_ENCRYPTION_KEY_FILE` |
| `postgres_password` | `POSTGRES_PASSWORD_FILE` (conteneur PostgreSQL) |
| `database_url` | `DATABASE_URL_FILE` |

Les clés des fournisseurs de modèles se créent de la même façon, sans les passer en argument d'une commande (elles resteraient dans l'historique) :
```
(umask 077; read -rs V && printf '%s\n' "$V" > /srv/egen/secrets/openai_api_key)
```

Le processus de l'application doit pouvoir **lire** les fichiers : sous conteneur, accorder la lecture à l'utilisateur non-root de l'image (réglé avec T2.2 et T2.4).

**Sauvegarder `app_encryption_key` à part de la base** : sans elle, les secrets enregistrés en base sont irrécupérables.

## 3. Rotation
Un secret est lu au démarrage : après tout changement, redémarrer **tous** les rôles. Remplacer un fichier de façon atomique (écrire à côté, puis `mv`).

| Secret | Procédure |
|---|---|
| Clé d'un fournisseur ou d'une intégration | Créer la nouvelle clé chez le fournisseur, remplacer le fichier, redémarrer, vérifier, puis révoquer l'ancienne. |
| Mot de passe PostgreSQL | 1. `\password langconfig` dans `psql` (saisie masquée). 2. Remplacer `postgres_password` et `database_url` (mot de passe encodé pour une URL). 3. Redémarrer. Les connexions déjà ouvertes restent valides jusqu'au redémarrage. |
| `APP_ENCRYPTION_KEY` | **Ne pas remplacer seul** : les valeurs chiffrées en base deviendraient illisibles. Tant que T4.9 (re-chiffrement versionné) n'est pas faite : sauvegarder la base et l'ancienne clé, remplacer la clé, redémarrer, puis **ressaisir** chaque secret enregistré dans l'application (clés de fournisseurs, modèles locaux). |
| Fuite avérée | Révoquer chez le fournisseur d'abord, puis appliquer la ligne correspondante. |

## 4. Limites connues
- Les secrets sont dans la mémoire et l'environnement du processus ; les sous-processus (serveurs MCP, outils en ligne de commande) en héritent jusqu'à T4.8.
- Les clés saisies dans l'interface restent chiffrées en base (mécanisme de l'amont).
- Le masquage général des secrets dans les journaux et les événements relève de T4.9.

## 5. Vérifier
```
python scripts/egen/check_secrets.py            # vrais processus
python scripts/egen/check_secrets.py --docker   # ajoute un vrai conteneur et `docker inspect`
```
Prérequis : environnement du backend, et `DATABASE_URL` pointant vers un PostgreSQL d'administration **jetable** (le script y crée puis supprime un rôle et une base).
