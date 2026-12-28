# Connecteur d'exemple Java / Quarkus

Même carnet de fiches que [la référence Python](../connector-reference/), avec la même description (`manifest.json`, au dossier Python). Java 21 et Maven.

```
mvn -B package
REFERENCE_TOKEN=un-secret java -jar target/quarkus-app/quarkus-run.jar      # écoute sur 127.0.0.1:9000
# depuis backend/
MCP_SECRET_REFERENCE=un-secret EGEN_EGRESS_ALLOW=127.0.0.1:9000 \
  python -m egen.connectors verify ../examples/connector-reference/manifest.json --samples ../examples/connector-reference/verify.json
```
Fichiers : `Security.java` (jeton), `Health.java` (santé), `Items.java` (outils). La vérification est rejouée par le workflow `EGEN images`.
