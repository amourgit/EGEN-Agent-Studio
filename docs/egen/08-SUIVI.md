# Suivi d'avancement

| | |
|---|---|
| **Statut** | Fichier de suivi vivant — révision 1 |
| **Dernière mise à jour** | 24 décembre 2026 |
| **Référence** | Les tâches, leurs dépendances et leurs critères de validation sont dans [07-PLAN-DE-TRAVAIL.md](07-PLAN-DE-TRAVAIL.md) |

## Règles de mise à jour

1. Une tâche passe à `[x]` **seulement** quand tous ses critères de validation sont vrais et que la suite de contrôles complète est passée sur l'ensemble du dépôt.
2. À chaque tâche terminée : cocher la case, noter la date et le commit dans le journal en bas de page, pousser sur `main`, puis commencer la tâche suivante.
3. Toute tâche ajoutée au plan est ajoutée ici avec le même identifiant, et inversement. Le contrôle de cohérence est la tâche T0.4.
4. États : `[ ]` à faire · `[~]` en cours · `[x]` terminée · `[!]` bloquée (cause notée dans le journal) · `[-]` différée sur décision du responsable (motif noté dans le journal).
5. Le contrôle `python scripts/egen/check_suivi.py` vérifie la cohérence avec le plan (identifiants, titres, dépendances, journal, prochaine tâche, liens). Il est exécuté en CI.

## Prochaine tâche

**T8.1 — Journaux structurés**

## Avancement par phase


### PHASE P0 — Cadrage et socle du dépôt

- [x] **T0.0** — Dossier documentaire initial
- [x] **T0.1** — Figer la base amont
- [x] **T0.2** — Conformité de licence et attribution
- [x] **T0.3** — Conventions de dépôt
- [x] **T0.4** — Fichier de suivi vivant
- [x] **T0.5** — Reproduire la base de référence
- [-] **T0.6** — Inventaire des dépendances et de leurs licences
- [-] **T0.7** — Inventaire des ressources non code
- [x] **T0.8** — Verrouillage des dépendances
- [x] **T0.9** — Politique de synchronisation avec l'amont
- [x] **T0.10** — Traiter les avis de sécurité de la base de référence

### PHASE P1 — Audit technique approfondi

- [x] **T1.1** — Cartographie du backend
- [x] **T1.2** — Cartographie du frontend
- [x] **T1.3** — Audit du moteur agentique
- [x] **T1.4** — Audit du RAG et de la mémoire
- [x] **T1.5** — Audit des outils et intégrations
- [x] **T1.6** — Audit de sécurité de base
- [x] **T1.7** — Audit de l'extensibilité et des middlewares
- [x] **T1.8** — Audit de l'exploitabilité
- [x] **T1.9** — Audit du code expérimental et du code mort
- [x] **T1.10** — Plan de transformation et clôture des décisions
- [x] **T1.11** — Retirer le code mort

### PHASE P2 — Construction, paquetage et déploiement autonome

- [x] **T2.1** — Structure de déploiement
- [x] **T2.5** — Rôles de processus (`EGEN_ROLE`)
- [x] **T2.6** — Configuration validée
- [x] **T2.7** — Secrets
- [x] **T2.8** — Migrations en production
- [x] **T2.2** — Image backend
- [x] **T2.3** — Image frontend
- [x] **T2.4** — Compose complet avec profils
- [x] **T2.9** — Sauvegarde et restauration
- [-] **T2.10** — Chaîne de livraison (CI/CD)
- [-] **T2.11** — Versionnement et publication
- [-] **T2.12** — Mode hors ligne
- [-] **T2.13** — Kubernetes
- [-] **T2.14** — Procédures d'installation, de mise à jour et de retour arrière

### PHASE P3 — Fiabilité d'exécution et montée en charge

- [-] **T3.1** — Rôles réellement répliquables
- [-] **T3.2** — Bus d'événements interchangeable
- [-] **T3.3** — Sessions d'agents sans état local ; fin du repli silencieux
- [-] **T3.4** — File de tâches durable
- [-] **T3.5** — Annulation et échéances
- [-] **T3.6** — Limitation de débit et quotas partagés
- [-] **T3.7** — Planificateur et déclencheurs fiables
- [-] **T3.8** — Arrêt gracieux
- [ ] **T3.9** — Budgets, garde-fous et interrupteur général
- [ ] **T3.10** — Tests de résilience

### PHASE P4 — Socle de sécurité

- [x] **T4.1** — Identité : port, jetons de service, OIDC
- [x] **T4.2** — Démarrage sécurisé par défaut
- [x] **T4.3** — Authentification de toutes les routes
- [x] **T4.4** — Portées techniques et `AuthorizationPort`
- [-] **T4.5** — Contexte d'acteur et `scope_ref`
- [x] **T4.6** — Classes de risque et approbations configurables
- [x] **T4.7** — Contrôle de sortie réseau
- [x] **T4.8** — Durcissement des outils fichiers et processus
- [x] **T4.9** — Secrets : rotation et non-fuite
- [-] **T4.10** — Journal d'audit renforcé
- [-] **T4.11** — Défense contre l'injection de consignes par le contenu des outils
- [x] **T4.12** — Webhooks entrants durcis
- [x] **T4.13** — En-têtes, transport, tailles
- [-] **T4.14** — Modèle de menaces final et tests de sécurité automatisés

### PHASE P5 — Interfaces externes

- [x] **T5.1** — Spécification OpenAPI `/v1`
- [-] **T5.2** — Exécutions `/v1/runs`
- [-] **T5.3** — Idempotence
- [-] **T5.4** — Flux d'événements reprenable
- [-] **T5.5** — Approbations
- [-] **T5.6** — Agents et workflows comme ressources
- [-] **T5.7** — Webhooks sortants et outbox
- [-] **T5.8** — Enveloppe CloudEvents et catalogue d'événements
- [-] **T5.9** — Adaptateurs de bus externes (entrée et sortie)
- [-] **T5.10** — Serveur MCP
- [x] **T5.11** — Client MCP HTTP et sessions fiables
- [-] **T5.12** — Import d'outils depuis OpenAPI
- [-] **T5.13** — Ligne de commande
- [-] **T5.14** — SDK Python et TypeScript
- [-] **T5.15** — Évaluation : endpoint compatible OpenAI et protocole agent-à-agent
- [-] **T5.16** — Tests de contrat et politique de version

### PHASE P6 — Contrat de connecteur côté agent

- [x] **T6.1** — Spécification du contrat de connecteur
- [x] **T6.2** — Registre de connecteurs
- [x] **T6.3** — Enveloppe d'appel standard
- [x] **T6.4** — Résilience par connecteur
- [x] **T6.5** — Mode simulation (dry-run)
- [x] **T6.6** — Connecteur de référence et kit de conformité
- [x] **T6.7** — Santé et découverte
- [x] **T6.8** — Guide du développeur de connecteurs

### PHASE P7 — Moteur agentique : consolidation et définitions en code

- [ ] **T7.1** — Moteur par défaut et capacités
- [ ] **T7.2** — Définitions d'agents et de workflows en code
- [ ] **T7.3** — Passerelle de modèles
- [ ] **T7.4** — Mémoire et isolation
- [ ] **T7.5** — Connaissance (RAG) : une chaîne unique derrière un port
- [ ] **T7.6** — Superviseur et essaim durcis
- [ ] **T7.7** — Sous-agents dynamiques sûrs
- [ ] **T7.8** — Approbation humaine robuste
- [ ] **T7.9** — Banc d'évaluation
- [ ] **T7.10** — Bibliothèque d'agents de référence

### PHASE P8 — Observabilité et exploitation

- [ ] **T8.1** — Journaux structurés
- [ ] **T8.2** — Traces OpenTelemetry
- [ ] **T8.3** — Métriques Prometheus
- [ ] **T8.4** — Sondes de santé
- [ ] **T8.5** — Traçage d'appels de modèles (Langfuse) en option
- [ ] **T8.6** — Tableaux de bord et alertes
- [ ] **T8.7** — Suivi des coûts et des jetons
- [ ] **T8.8** — Rétention et nettoyage
- [ ] **T8.9** — Runbooks et objectifs de service

### PHASE P9 — Interface d'administration et identité du produit

- [ ] **T9.1** — Client d'API unifié et authentifié
- [ ] **T9.2** — Connexion et gestion des jetons de service
- [ ] **T9.3** — Écrans d'exploitation
- [ ] **T9.4** — Écrans de connecteurs
- [ ] **T9.5** — Écrans d'agents en code
- [ ] **T9.6** — Identité du produit
- [ ] **T9.7** — Internationalisation
- [ ] **T9.8** — Traitement des modules expérimentaux
- [ ] **T9.9** — Accessibilité, adaptation aux écrans, performance

### PHASE P10 — Qualité, documentation, recette, version 1.0

- [ ] **T10.1** — Stratégie de tests
- [ ] **T10.2** — Tests d'intégration en conteneurs
- [ ] **T10.3** — Tests de bout en bout navigateur
- [ ] **T10.4** — Tests de charge
- [ ] **T10.5** — Revue de sécurité interne
- [ ] **T10.6** — Exercice de reprise après sinistre
- [ ] **T10.7** — Documentation complète
- [ ] **T10.8** — Revue finale des licences et conformité
- [ ] **T10.9** — Recette
- [ ] **T10.10** — Version 1.0.0


## Branche de travail

Le travail se fait sur le fork, dans la branche `egen/p0-cadrage-socle` (phase P0), jamais directement sur `main`. La fusion dans `main` se fait sur décision du responsable.

## Journal d'avancement

| Date | Tâche | Résultat | Commit |
|---|---|---|---|
| 2026-12-18 | T0.0 | Dossier documentaire initial rédigé (documents 00 à 10, plan, suivi) ; exception `.gitignore` pour `docs/egen/` | `69730ae` |
| 2026-12-18 | T0.1 | Étiquette `upstream-eb786cf` créée et poussée ; remote `upstream` déclaré ; l'amont n'a pas de commit plus récent ; procédure initiale écrite | `7a3c9b9` |
| 2026-12-18 | T0.2 | `NOTICE` créé ; règles et gabarits d'en-têtes (`operations/licence-et-en-tetes.md`) ; ADR-021 ; contrôle automatique `scripts/egen/check_license_integrity.py` avec auto-test (521 en-têtes amont vérifiés) et workflow `egen-compliance.yml` | branche `egen/p0-cadrage-socle` |
| 2026-12-18 | T0.3 | Dossiers `backend/egen/`, `backend/tests/egen/`, `src/egen/`, `deploy/`, `sdk/` créés ; `CONTRIBUTING-EGEN.md` (branches, commits, suite de contrôles, définition de « terminé ») ; `.github/CODEOWNERS` ; modèle de demande de fusion | branche `egen/p0-cadrage-socle` |
| 2026-12-18 | T0.4 | `scripts/egen/check_suivi.py` avec auto-test (8 cas) ; job `suivi-coherence` ajouté au workflow `egen-compliance.yml` | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T0.6, T0.7 | Différées sur décision du responsable (« laisser les histoires de licence, le code d'abord »). La dépendance de T0.8 a été ramenée à T0.5. À reprendre avant toute distribution à des tiers et au plus tard avant T10.8. | — |
| 2026-12-19 | T0.5 | Base de référence reproduite : `ruff`, 731 tests backend, 8 tests navigateur Hermes, lint/types/build, audit Python (289 paquets) passent ; `npm audit` échoue (14 paquets) ; test de fumée de bout en bout réussi (agent, chat en flux, workflow). 7 constats F1 à F7. Rapport `rapports/baseline.md`, outils `scripts/egen/baseline/` | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T0.8 | Verrouillage Python avec empreintes (`backend/requirements.lock.txt`, `requirements-dev.lock.txt`, 335 + 1 paquets) ; environnement reconstruit uniquement depuis le verrou : 276 paquets identiques, `pip check` propre, 731 tests réussis ; régénération idempotente ; contrôle de synchronisation et 2 jobs CI ; politique `operations/mise-a-jour-dependances.md` ; ADR-022 | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T0.9 | Politique de synchronisation complète (cadence, critères, procédure, conflits) ; journal `rapports/upstream-sync.md` ; essai réel : 7 commits de sécurité amont, 6 repris sans conflit, 1 en conflit (lock et config de `vite`) | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T0.10 | `npm audit` : 14 → 0 vulnérabilité (6 commits de sécurité amont repris, `npm audit fix`, KaTeX 0.19.1 avec surcharge) ; `pip-audit` sur le verrouillage complet : 332 paquets, 0 vulnérabilité ; lint, types, build, 8 tests Hermes, 731 tests backend réussis. Rapport `rapports/avis-securite-baseline.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T1.1 | Cartographie du backend : 295 routes (239 chemins) toutes sans authentification, 36 tables, 26 migrations, 33 services ; couplage circulaire `core` ↔ `services` ; 11 constats de routes (R1 à R11), dont `eval` d'expressions de workflow (menace M18, ajoutée à T4.8). Scripts `inventory_routes.py` et `inventory_backend.py` ; `audit/backend.md`, `routes.csv`, `backend-inventaire.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T1.2 | Cartographie du frontend : 231 fichiers, 70 558 lignes, 10 vues pilotées par un état (pas de routes d'URL), 124 chemins d'API appelés par un écran sur 238 ; constats F-1 à F-11 dont `EventSource` incompatible avec un en-tête d'authentification (ADR-023), 14 `fetch` contournant le client, adresse d'API fixée à la compilation, `react-query` inutilisé. Script `inventory_frontend.py`, colonne `zones_interface` de `routes.csv`, `audit/frontend.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-19 | T1.3 | Audit du moteur : exécution durable **absente** (colonnes 023 à 026 jamais lues ni écrites ; workflows manuels dans le processus de l'API ; file `background_tasks` sans bail ni reprise, reprises immédiates) ; graphe orchestrateur, `supervisor.py`, `swarm.py`, `delegation.py` = code mort ; cause du 500 de `/api/chat/message` = `invoke` synchrone ; ADR-018 révisée (`egen_runs`), ADR-006 et T3.4 recalés sur `background_tasks`. `audit/moteur.md` ; état des lieux corrigé | branche `egen/p0-cadrage-socle` |
| 2026-12-20 | T1.4 | Audit du RAG et de la mémoire (essais réels) : deux chaînes d'indexation disjointes ; documents téléversés écrits dans une table commune **jamais relue** ; recherche de l'API inopérante (projet jamais `ready`, session synchrone dans un `async with`) ; embeddings codés en dur et partant vers `api.openai.com` malgré `OPENAI_BASE_URL` ; réglages d'embeddings et de découpage sans effet ; 4 mécanismes de mémoire. T7.5 réécrit. `audit/rag-memoire.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-20 | T1.5 | Audit des outils et intégrations : classes de risque proposées pour les 21 outils natifs, les gabarits et les serveurs MCP ; `read_file`/`ls`/`glob`/`grep` **non confinés** ; gabarits SQL vulnérables à l'injection ; `memory_store` factice ; `public_http` conservé pour `web_fetch`/`http_request` puis remplacé par T4.7 ; MCP en `npx -y` sans version, 3 paquets sur 4 inexistants ; `fastapi-mcp` inutilisé. `audit/outils.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-20 | T1.6 | Audit de sécurité : 21 menaces avec état constaté (M19 à M21 ajoutées) ; **M18 critique** : l'`eval` d'expressions de workflow est contournable (accès à `subprocess.Popen` démontré avec des « builtins » vides), soit exécution de code à distance sans authentification ; journal d'audit **jamais écrit** ; secret de webhook en clair et renvoyé par l'API, signature facultative ; limiteur de débit contournable par `X-Forwarded-For` ; clé de chiffrement publique par défaut tant que `ENVIRONMENT` est absent ; routes Codex/Hermes fermées par défaut (correction de R4). `audit/securite.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-20 | T1.7 | Audit de l'extensibilité : deux chemins d'agents, deux régimes de middleware ; 6 middlewares maison actifs par défaut, 10 par configuration, environ 1 600 lignes jamais câblées ; **le filtre d'outils par rôle est décoratif** (aucun contexte d'identité fourni, noms d'outils inexistants) ; `LoggingMiddleware` journalise des extraits de conversations ; les agents profonds ne passent par aucun middleware maison (contrôles à poser au niveau de l'exécution d'outil) ; tableau de 14 points d'extension avec risque de conflit. `audit/extensibilite.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | T1.8 | Audit de l'exploitabilité, 4 expériences de panne : arrêt brutal = tâche `in_progress` éternelle ; arrêt propre = attend la fin de l'exécution (29,1 s, sans borne) ; base arrêtée = routes 500 (hôte et port divulgués) mais santé 200, reprise automatique en 6 s ; démarrage sans base = API prête en 34,7 s, sans points de sauvegarde, santé « healthy » trompeuse. 12 constats X-1 à X-12 ; `DEBUG` vrai par défaut. `audit/exploitation.md` ; `FAKE_DELAY` ajouté au faux fournisseur | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | T1.9 | Audit du code expérimental et du code mort, outil `find_dead_code.py` : **36 modules backend (11 739 lignes sans test) et 32 fichiers frontend (8 011 lignes) inatteignables**, soit environ 13 % du code ; décisions par élément (supprimer / fermer par défaut / conserver) ; Hermes n'accepte que la boucle locale ; ADR-011 précisée ; **tâche T1.11 ajoutée** (retrait du code mort) ; T9.8 réduit. `audit/experimental.md`, `audit/code-mort.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | T1.10 | Synthèse des huit audits (`audit/synthese.md`) ; tableau conserver/adapter/développer/remplacer révisé ; **noms définitifs des tables** (`egen_*`, aucune clé étrangère vers l'amont, colonnes ajoutées à `background_tasks` et `audit_logs`) ; **ADR-024** (environnement Alembic séparé pour éviter une deuxième tête de migrations) ; ADR-019 et ADR-020 closes avec dates de révision ; règle d'exposition renforcée (authentification **et** remplacement des `eval`) | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | maintenance | Nouvel avis `parse5` (déni de service, gravité haute) apparu après T0.10 : `npm audit fix`, 0 vulnérabilité, contrôles frontend réussis (voir `rapports/avis-securite-baseline.md` §4) | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | T1.11 | Code mort retiré en 3 commits : backend (31 fichiers, environ 11 600 lignes de code), frontend (28 fichiers, page Community, coque Tauri, 8 paquets), MCP (6 définitions inutilisables sur 19) et dépendances (`react-query`, `@tauri-apps/*`, `fastapi-mcp`). 731 tests, build, lint, types, 8 tests Hermes, audits réussis. L'outil de détection a manqué un import dynamique de paquet retiré (attrapé par `tsc`). Audit des outils corrigé : 19 définitions MCP (et non 4), 9 actives par défaut. `rapports/code-mort-retire.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-21 | T2.1 | Arborescence `deploy/` (`docker`, `compose`, `kubernetes`, `observability`, `scripts`) avec un README par dossier (contenu prévu, tâche, état) et rappel de la règle d'exposition | branche `egen/p0-cadrage-socle` |
| 2026-12-23 | T2.5 | Rôles de processus `api`, `worker`, `scheduler`, `all` (`EGEN_ROLE`, `python -m egen.bootstrap`) : 27 tests unitaires ; vérification avec de **vrais processus** : `api` seul ne traite aucune tâche, `worker` en traite et n'expose que la santé, seul `scheduler` déclenche les planifications, `all` identique à l'original. Constat : `enqueue` exige les gestionnaires dans le processus qui met en file (corrigé par une étape dédiée) ; un échec de mise en file bloque les planifications suivantes (→ T3.7). `operations/roles-de-processus.md`, `scripts/egen/check_roles.py` | branche `egen/p0-cadrage-socle` |
| 2026-12-23 | maintenance | Nouvel avis `axios` (gravité haute) : `npm audit fix`, 0 vulnérabilité (voir `rapports/avis-securite-baseline.md` §4) | branche `egen/p0-cadrage-socle` |
| 2026-12-23 | T2.6 | Configuration validée : registre de 64 variables (`backend/egen/config/`), validation au démarrage en **mode strict** (dès que `EGEN_ROLE` est défini : `ENVIRONMENT` obligatoire, types, fautes de frappe `EGEN_*` et clés `.env`, règles de `staging`/`production`) et mode tolérant sinon ; **démarrage strict** (`EGEN_STRICT_STARTUP`) ; `variables.md` généré ; contrôle automatique que toute variable lue par le code est documentée ; 59 tests ; lanceur refuse une configuration invalide (code 2). `scripts/egen/gen_variables_doc.py` | branche `egen/p0-cadrage-socle` |
| 2026-12-24 | T2.7 | Secrets : `SecretProviderPort` (environnement, fichier), `*_FILE` pour tous les secrets (ADR-025), refus si les deux formes ou si le fichier est illisible, génération à l'installation (`python -m egen.secrets generate`), rotation documentée. **Fuite corrigée** : la validation T2.6 recopiait la valeur refusée d'un secret. Prouvé avec de vrais processus et un conteneur (`check_secrets.py --docker` : rien dans `inspect`, `logs`, l'environnement initial). Conteneur d'essai avec le `/usr` de l'hôte : à rejouer sur l'image officielle (T2.2, T2.4). `operations/secrets.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-24 | T2.8 | Rôle ponctuel `migrate` (`--check`, `--wait`, verrou), deux chaînes (chaîne du fork créée, vide), garde de démarrage placée avant la création de tables. Base ancienne : les 4 rôles refusent ; après `migrate`, les 4 démarrent (`check_migrations.py`). « Révision de base amont » testée comme une installation LangConfig au commit de base (chaîne amont à jour, sans chaîne du fork) : adoptée sans perte. La déclaration Compose du service revient à T2.4. `operations/migrations.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-25 | T2.2 | Image backend (`deploy/docker/backend.Dockerfile`) : multi-étapes, base figée par empreinte, utilisateur 10001, lecture seule, rôle en argument, `/healthz`, modèle d'embeddings figé, navigateur en option. Workflow `EGEN images` : construction, contrôle sans Internet (rôles, secrets T2.7, migrations T2.8, vecteurs), Chromium, audit du verrouillage. Mesures : **4 379 Mo, 478 s** (bibliothèques GPU du verrouillage ; variante CPU à étudier). Outils de test hérités retirés de l'image. Avis corrigés : `pypdf`, `transformers` ; exception `pillow` jusqu'au 23/01/2027 (`operations/mise-a-jour-dependances.md` §7). Run 51711162975 | `acfba36` |
| 2026-12-25 | T2.3 | Image de l'interface (`deploy/docker/web.Dockerfile`), nginx non-root en lecture seule, bases figées. `EGEN_API_UPSTREAM` choisie au démarrage et validée strictement ; `/api` et `/health` relayés, flux sans tampon (ADR-026). Même image testée avec deux adresses d'API (`check_web.py`, run 51715209046) : **29 Mo, 57 s**. `src/config/api.ts` ne fige plus `localhost:8780`. Liste des écarts avec l'amont complétée (T2.2, T2.3) | `dc77a81` |
| 2026-12-25 | T4.1 | `IdentityPort` : jetons de service (hachés, expiration, rotation, révocation), OIDC (liste blanche d'algorithmes, clés injoignables = refus), mode développement. Table `egen_api_tokens` (chaîne du fork, `egen_0002`), commandes `python -m egen.identity`. Routes non encore protégées (T4.3). Ordre modifié à la demande du responsable : « chemin court » (T2.4, T4.1 à T4.3 avec T3.1 et T3.6, T4.8, T2.9, connecteurs P6 et leurs dépendances). `operations/authentification.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T2.4 | `deploy/compose/` : `init.sh` (secrets), base → `migrate` → rôles → interface, profils `redis`, `local-models`, `observability`, `proxy` ; ports sur `127.0.0.1` seulement ; images tierces figées. `check_compose.sh` : installation depuis zéro, agent, flux et workflow via l'interface, limite de débit par utilisateur, aucun secret visible, chaque profil seul ; contrôle T2.7 rejoué sur l'image officielle. Défaut corrigé : rôles en collision sur les tables LangGraph. Limites : `delivery` absent (T5.7) ; Redis sans usage ; pas encore de métriques applicatives (T8.1) | `11a3dc0` |
| 2026-12-26 | T2.9 | `backup.sh` / `restore.sh` (Compose) : base par les outils du serveur, volumes, rétention, refus d'une sauvegarde altérée ou d'une autre clé avant toute écriture. Testé en CI : sauvegarde, destruction, restauration, intégrité, agent exécuté. La clé est à sauvegarder à part. `backup_database.py` (hors Compose) reste limité à la base : écart avec l'objet de la tâche. `operations/sauvegarde-restauration.md` | `2aae7a5` |
| 2026-12-26 | T2.10 à T2.14 | **Différées** sur décision du responsable (« chemin court », à reprendre ensuite) : chaîne de livraison, versions, hors ligne, Kubernetes, procédures | — |
| 2026-12-26 | T4.2 | Hors développement, démarrage refusé sans authentification valide (indépendamment du mode strict) ; `EGEN_CORS_ORIGINS` (aucune origine par défaut en production, `*` refusé) ; avertissements. Les routes restent ouvertes jusqu'à T4.3. `operations/authentification.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | Ordre | T4.3 avancée : sa dépendance à T3.6 est retirée du plan, pour protéger l'API au plus tôt. **Phase P3 différée.** Constat : l'interface exécute les workflows dans le processus `api` (tâche d'arrière-plan), pas dans le `worker` ; événements en direct et approbations humaines vivent en mémoire. Le critère de T3.1 exige donc d'abord T3.2 et T3.4. **Une seule réplique `api`** jusque-là | — |
| 2026-12-26 | T4.3 | Toutes les routes exigent une identité (liste publique figée par un test qui parcourt les routes) ; cookie de session `HttpOnly` et écran de connexion, vérifié dans un vrai navigateur (`check_login.mjs`) ; limitation de débit par jeton, `X-Forwarded-For` plus cru ; webhook anonyme : signature exigée. **Failles corrigées** : XSS et absence de `state` au retour Google. Portées : T4.4. `operations/authentification.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T4.4 | `AuthorizationPort` et portées `read`/`execute`/`write`/`approve`/`admin` ; non classé = `admin`. Table par route générée et contrôlée par test, matrice route × portée. Outils : contrôle avant tout outil LangChain avec les droits du lanceur, y compris en tâche d'arrière-plan. Journal `egen_audit_log` (refus et actions ; écriture impossible = refus). `operations/authentification.md`, `portees.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T4.5, T4.6 | **Différées** (« chemin court ») : cloisonnement des données par `scope_ref`, politique d'approbation par classe de risque | — |
| 2026-12-26 | T4.7 | `egen/egress` : public sur ports web, privé seulement si listé (`EGEN_EGRESS_ALLOW`), lien local refusé, vérification à la connexion. Appliqué aux outils natifs et personnalisés, images, bases de données ; un test interdit tout nouvel appel direct. Non couverts : fournisseurs de modèles, processus MCP (T4.8). Webhooks sortants et connecteurs n'existent pas encore. `operations/sorties-reseau.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T4.8 | Évaluateur à liste blanche (plus aucun `eval`), fichiers confinés, SQL à paramètres liés, calculatrice bornée, MCP et Codex désactivés par défaut hors développement, environnement des sous-processus purgé. Corrigé aussi : injection dans le code exporté, export conditionnel cassé. Limites : filtre MongoDB par substitution, paquets MCP non figés, cloisonnement par projet (T4.5). `operations/durcissement-outils.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T4.9 à T4.14 | **Différées** (« chemin court ») : masquage des secrets, audit chaîné, injection de consignes, anti-rejeu des webhooks, limites de taille, analyse statique | — |
| 2026-12-26 | T5.1 | `docs/egen/api/openapi-v1.yaml` (OpenAPI 3.1) : toutes les ressources de 03-INTERFACES §2.2, erreurs, pagination, idempotence, portées fines ; validée (`openapi-spec-validator`) et testée. **Revue par le responsable : en attente.** Écart corrigé : les portées documentées §2.3 n'étaient pas reprises par T4.4 ; elles sont désormais attribuables pour `/v1` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T5.2 à T5.10 | **Différées** (« chemin court ») : l'API `/v1` est spécifiée mais pas implémentée | — |
| 2026-12-26 | T5.11 | `egen/tools/mcp_http.py` : transport HTTP (bibliothèque officielle), en-têtes par secrets `MCP_SECRET_*`, TLS obligatoire hors développement, échéance, concurrence, aucune relance, changement de schéma journalisé, sorties contrôlées, classe de risque par outil. **Branché aux agents** (`mcp__serveur__outil`) : jusqu'ici aucun outil MCP ne leur parvenait. Testé contre un vrai serveur. L'interface ne les propose pas encore. `operations/mcp-distant.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T5.12, T5.13, T5.14, T5.15, T5.16 | **Différées** (« chemin court ») : import OpenAPI, SDK/CLI et autres interfaces de P5 | — |
| 2026-12-26 | T6.1 | `docs/egen/connecteurs/contrat-v1.md`, schémas du manifeste et de la réponse, exemple ; testés (abus refusés). Choix : noms d'outils sans point (contrainte des modèles), secrets `MCP_SECRET_*`, outils `destructive` **bloqués** tant que T4.6 manque. **Revue par le responsable : en attente** | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.2 | Registre (`egen_connectors`), versions immuables et compatibilité SemVer, activation unique garantie par la base, routes `/v1/connectors` (problem+json, portées), commande `python -m egen.connectors`, retrait immédiat des outils d'un connecteur désactivé. Relais `/v1` par l'interface. Spécification : ajout de `PATCH /v1/connectors/{id}`, retrait de `secret_refs`. Outils destructifs désormais bloqués (contrat §5). `operations/connecteurs.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.3 | Enveloppe (trace, clé d'idempotence, exécution, acteur, portée, simulation, échéance), réponses vérifiées et erreurs explicites ; connecteur de test recevant tous les en-têtes. La clé reste la même si le moteur rejoue le même appel d'outil | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.4 | Relances réservées aux outils idempotents (attente dispersée), disjoncteur avec reprise, limite de débit par outil, concurrence par connecteur. En mémoire, par processus | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.5 | `X-Egen-Dry-Run` de la requête jusqu'au connecteur ; lectures exécutées ; outils sans simulation bloqués (ou factices) ; outils ordinaires d'écriture bloqués. Démontré sans effet sur le connecteur de référence. Pas encore dans l'interface ni pour les exécutions planifiées | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.6 | Connecteur de référence (`examples/connector-reference/`) et `python -m egen.connectors verify` : 9 règles ; la référence passe, un connecteur défectueux échoue sur chaque règle violée | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.7 | Surveillance périodique dans le rôle `scheduler` : santé et outils servis, états `healthy`/`degraded`/`unhealthy`, événement `connector.health_changed` journalisé, dépréciations signalées. **Métriques : avec T8.1.** Pas d'envoi externe (webhooks différés) | branche `egen/p0-cadrage-socle` |
| 2026-12-26 | T6.8 | **En cours** : guide et exemple Python. Reste l'exemple Java/Quarkus, qui doit passer la vérification | — |
| 2026-12-26 | T6.8 | Exemple Java/Quarkus compilé et conforme aux 9 règles en CI (`EGEN images`, travail « Connecteur Java »). **Fin du chemin court** | `3b73abf` |
| 2026-12-26 | T4.6 | **Reprise des tâches différées** (demande du responsable : tout terminer avant les essais en production). Approbation durable avant tout outil, `destructive` et non classé non dispensables, une approbation = une exécution, délai = refus ; `/v1/approvals`, commande et panneau dans l'interface (essayé dans un navigateur). Corrigé au passage : cookie de session limité à `/api`. `operations/approbations.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-27 | T4.9 | Sel propre à l'installation (`egen_0006`), `APP_ENCRYPTION_KEYS_OLD` et `python -m egen.crypto rotate` (testé sur une vraie base : aucune perte, tout ou rien), clé publique refusée sauf développement déclaré, masquage des journaux, traces, événements et résultats MCP, invite contenant un secret bloquée. `operations/secrets.md` | branche `egen/p0-cadrage-socle` |
| 2026-12-27 | T4.12 | Signature et horodatage obligatoires, anti-rejeu en base, limite de taille, secret chiffré et montré une fois, réponse uniforme pour un appelant anonyme | branche `egen/p0-cadrage-socle` |
| 2026-12-27 | T4.13 | Taille des requêtes (y compris sans `Content-Length`), en-têtes de sécurité API et interface, HSTS au proxy, guide. **Reste :** contrôle du type des fichiers envoyés | branche `egen/p0-cadrage-socle` |
| 2026-12-31 | Correctif (T4.4, T4.6, T6.5) | **Faille corrigée** : sous le moteur Google ADK, les outils étaient appelés directement, sans contrôle des droits, approbation ni simulation. Prouvé puis fermé avec le vrai moteur. Avis CVE-2026-18236 : `google-adk` 2.17.1, `mcp` déclaré | branche `egen/p0-cadrage-socle` |
