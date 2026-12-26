# Sauvegarde et restauration (T2.9) — installation Compose

## 1. Ce qui est sauvegardé
| Élément | Où | Sauvegardé |
|---|---|---|
| Base PostgreSQL | volume `postgres_data` | oui (`database.dump`, outils du conteneur, donc à la version du serveur) |
| Travail, artefacts, images | volumes `app_data`, `app_outputs`, `app_storage` | oui (`volumes.tar.gz`) |
| **Clé de chiffrement et secrets** | `deploy/compose/secrets/` | **non : à copier à part**, en lieu sûr. La sauvegarde ne contient que l'empreinte de la clé |
| Redis, modèles Ollama, Prometheus, Loki, Grafana, Caddy | leurs volumes | non |

Une sauvegarde contient les données des utilisateurs : droits limités au propriétaire, à chiffrer avant tout transfert.

## 2. Sauvegarder
```
deploy/compose/backup.sh                       # dans deploy/compose/backups/, 7 conservées
deploy/compose/backup.sh --keep 30 /srv/sauvegardes
```
Par défaut l'interface, l'API, le travailleur et le planificateur sont **arrêtés** le temps de la copie, puis relancés : base et fichiers restent cohérents. `--online` évite l'arrêt ; la base reste cohérente, mais un fichier en cours d'écriture peut être incomplet.

La planification est à confier à l'hôte, par exemple dans `crontab` : `0 2 * * * /chemin/deploy/compose/backup.sh /srv/sauvegardes`. Copier ensuite les dossiers hors de la machine.

Un projet Compose nommé autrement : définir `COMPOSE_PROJECT_NAME` (et `COMPOSE_FILE`, `EGEN_SECRETS_DIR` au besoin).

## 3. Restaurer
1. Installer la plateforme (même version ou plus récente) et replacer les secrets sauvegardés. Sur une machine neuve : copier le dossier `secrets/` **avant** `init.sh`, qui ne remplace aucun fichier existant.
2. `deploy/compose/restore.sh /srv/sauvegardes/egen-<date> --yes`

Avant toute écriture, le script refuse : une sauvegarde incomplète ou altérée, et une clé différente de celle de la sauvegarde. `--other-key` passe outre ; les clés de fournisseurs enregistrées en base devront alors être ressaisies.

La base et les volumes de travail sont **remplacés**. Les migrations sont ensuite appliquées si la sauvegarde vient d'une version antérieure. Restaurer une version plus récente que le code est refusé au démarrage.

Si la restauration échoue en cours de route, les rôles restent arrêtés : corriger, puis la relancer.

## 4. Limites
- Perte possible : tout ce qui suit la dernière sauvegarde (objectifs à fixer en T10.6).
- Installation sans Docker : `backend/scripts/backup_database.py` (hérité) ne sauvegarde que la base.

## 5. Vérifier
`scripts/egen/check_backup.sh`, exécuté à chaque changement par le workflow `EGEN images`.
