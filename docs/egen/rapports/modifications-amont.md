# Modifications des fichiers issus de LangConfig

Liste vivante des fichiers de l'amont modifiés dans ce fork (voir [02-ARCHITECTURE-CIBLE.md](../02-ARCHITECTURE-CIBLE.md) §6 et la tâche T0.9 du plan). Chaque ligne indique le fichier, la raison, la tâche et le commit.

| Fichier | Modification | Raison | Tâche |
|---|---|---|---|
| `.gitignore` | Ajout de l'exception `!docs/egen/` | L'amont ignore tout `docs/` sauf une liste blanche ; le dossier documentaire du fork doit être suivi par Git | T0.0 |
| `.env.example` | Section « EGEN Agent Studio » ajoutée en fin de fichier (`EGEN_ROLE`, `ENVIRONMENT`, `EGEN_STRICT_STARTUP`) | Variables du fork | T2.6 |
| `backend/main.py` | Trois lignes ajoutées après les routeurs : import et appel de `apply_role_to_app(app)` | Rôles de processus (`EGEN_ROLE`), sans effet pour le rôle `all` | T2.5 |
| `ruff.toml` | Ajout des scripts `scripts/egen/*.py` à la liste `include` | L'amont ne contrôle que les fichiers listés ; le script du fork doit l'être | T0.2 |
| `package.json` | `katex` porté à `^0.19.1` et ajout de `overrides.katex` ; versions de sécurité reprises de l'amont (`vite`, `cross-spawn`, `dompurify`, `follow-redirects`, `source-map-js`, `shell-quote`, `concurrently`) | Avis de sécurité (constat F1) | T0.10 |
| `package-lock.json` | Régénéré par les mises à jour ci-dessus et `npm audit fix` | Idem | T0.10 |
| `src/App.tsx`, `src/components/layout/ModernHeader.tsx` | Retrait de la vue et du bouton « Community » | Page maquette supprimée | T1.11 |
| `src/pages/SettingsPage.tsx`, `src/features/settings/ui/LocalWorkspaceSettings.tsx` | Retrait des branches qui appelaient la boîte de dialogue Tauri ; message « saisir le chemin » | Coque Tauri supprimée | T1.11 |
| `backend/schemas/mcp_tools.py` | Retrait de 6 définitions de serveurs MCP intégrés inutilisables | Paquets inexistants ou scripts absents | T1.11 |
| `backend/requirements.txt` | Retrait de `fastapi-mcp` | Dépendance jamais importée | T1.11 |
| `package.json`, `package-lock.json` | Retrait de `@tanstack/react-query`, `@tauri-apps/*`, du script `tauri` | Dépendances mortes | T1.11 |
| **Fichiers supprimés** | 31 fichiers backend (dont `api/mcp/`, `core/agents/specialized/`, `core/http/`, `orchestration/`, `api/schemas.py`), 28 fichiers frontend, `src-tauri/`, `src/lib/tauri-backend.ts`, `src/pages/CommunityPage.tsx` | Code mort (liste : `audit/code-mort.md`, `rapports/code-mort-retire.md`) | T1.11 |

Fichiers **ajoutés** par le fork (non issus de l'amont) à la racine ou hors dossiers `egen/` : `NOTICE`, `.github/workflows/egen-compliance.yml`.

## T2.7 — Secrets

| Fichier | Modification | Raison |
|---|---|---|
| `backend/config.py` | Appel de `load_file_secrets()` après `load_dotenv` | Secrets fournis par `*_FILE` |
| `backend/db/database.py` | Même appel avant la lecture de `DATABASE_URL` | Alembic et les scripts importent la base sans `config` |
| `backend/services/encryption.py` | Même appel avant la lecture de `APP_ENCRYPTION_KEY` | Jamais de repli silencieux sur la clé publique |
| `backend/scripts/backup_database.py` | Même appel avant la lecture de `DATABASE_URL` | Sauvegarde avec secrets par fichiers |
| `.env.example` | Exemples `*_FILE` commentés | Documentation |

## T2.2 — Avis de sécurité Python

| Fichier | Modification | Raison |
|---|---|---|
| `backend/requirements.txt` | `transformers` 5.25.1 ; `huggingface-hub` 2.x ; `sentence-transformers` devient une borne ; `pypdf>=7.2.0` ajouté | CVE-2026-145808, CVE-2026-150312 |
| `security/dependency-exceptions.json` | Exception `nltk` expirée retirée ; exception `pillow` ajoutée | CVE-2026-137940 sans correctif |
| `backend/tests/test_python_advisory_policy.py` | Jeu de données figé ; contrôle séparé du fichier réel | Les tests du moteur ne dépendent plus des exceptions en cours |

## T2.3 — Image de l'interface

| Fichier | Modification | Raison |
|---|---|---|
| `src/config/api.ts` | En production, adresse vide (même origine) au lieu de `http://localhost:8780` | Adresse choisie au démarrage du serveur web (ADR-026) |

## T4.1 — Identité

| Fichier | Modification | Raison |
|---|---|---|
| `backend/requirements.txt` | `PyJWT[crypto]` déclaré (déjà présent comme dépendance indirecte) | Vérification des jetons OIDC |

## T4.2 — Démarrage sécurisé

| Fichier | Modification | Raison |
|---|---|---|
| `backend/main.py` | Liste CORS figée remplacée par `cors_origins()` | Origines réglables (`EGEN_CORS_ORIGINS`), aucune par défaut hors développement |

## T4.3 — Authentification

| Fichier | Modification | Raison |
|---|---|---|
| `backend/main.py` | Intergiciel d'authentification et route de session | Toutes les routes protégées |
| `backend/middleware/rate_limit.py` | Clé = jeton vérifié, sinon adresse du client ; `X-Forwarded-For` n'est plus cru | Contournement possible |
| `backend/api/webhooks/routes.py` | Signature exigée pour un appelant non authentifié | Déclenchement anonyme possible |
| `backend/api/auth/google.py`, `backend/services/oauth_service.py` | `state` signé et vérifié ; pages d'erreur à messages fixes | Injection de code (XSS) et absence de contrôle anti-falsification |
| `src/main.tsx` | Écran de connexion (`features/auth/AuthGate.tsx`) | Interface avec authentification |

## T4.7 — Contrôle de sortie réseau

| Fichier | Modification | Raison |
|---|---|---|
| `backend/tools/public_http.py` | La vérification d'adresse passe par `egen.egress` | Liste blanche interne, ports publics |
| `backend/core/tools/factory.py`, `tools/native_tools.py`, `services/image_storage.py`, `core/agents/multimodal.py` | `httpx.AsyncClient` remplacé par `egress_client` ; bases de données vérifiées avant connexion | Appels sortants sans contrôle |
| `backend/api/workflows/routes.py` | `requests.get` remplacé par `egress_get` | Image d'un document exporté : adresse libre |

## T4.8 — Durcissement

| Fichier | Modification | Raison |
|---|---|---|
| `backend/core/workflows/executor.py` | Deux `eval` remplacés | Exécution de code à distance (M18) |
| `backend/core/codegen/langgraph.py` | Condition vérifiée puis réécrite ; noms assainis ; chaînes corrigées | Injection de code ; export d'un nœud conditionnel qui plantait toujours |
| `backend/tools/native_tools.py` | Fichiers confinés, exposant borné, Codex contrôlé | Lecture libre du disque, blocage du serveur |
| `backend/core/tools/factory.py` | Requêtes à paramètres liés, lecture seule réelle | Injection SQL |
| `backend/services/mcp_manager.py`, `codex_harness.py` | Profil, commandes admises, environnement purgé, limites | Secrets transmis aux sous-processus |

## T5.11 — Client MCP HTTP

| Fichier | Modification | Raison |
|---|---|---|
| `backend/core/agents/factory.py` | Chargement des outils `mcp__…` | Aucun outil MCP n'atteignait les agents |

## T6.2 — Registre des connecteurs

| Fichier | Modification | Raison |
|---|---|---|
| `backend/main.py` | Route `/v1/connectors` | Registre |

## T6.3 à T6.5 — Appels aux connecteurs

| Fichier | Modification | Raison |
|---|---|---|
| `backend/main.py` | Intergiciel de contexte d'exécution | Simulation et trace |

## T4.6 — Approbations

| Fichier | Modification | Raison |
|---|---|---|
| `backend/main.py` | Contrôle avant tout outil et route `/v1/approvals` | Approbation humaine |
| `src/main.tsx` | Panneau des demandes en attente | Décider depuis l'interface |
| `vite.config.ts` | Relais `/v1` en développement | Le panneau ne joignait pas l'API |

## T4.9 — Secrets

| Fichier | Modification | Raison |
|---|---|---|
| `backend/services/encryption.py` | Sel par installation, plusieurs clés, clé publique refusée hors développement déclaré, plus de texte chiffré renvoyé en cas d'échec | Constats d'audit |
| `backend/services/event_bus.py` | Événements masqués | Non-fuite |
| `backend/conftest.py` | `ENVIRONMENT=development` pour les tests | Exigé par la règle ci-dessus |

## T4.12, T4.13 — Webhooks et limites

| Fichier | Modification | Raison |
|---|---|---|
| `backend/api/webhooks/routes.py` | Signature et horodatage obligatoires, anti-rejeu, taille, adresse non falsifiable | Déclenchements non authentifiés ou rejouables |
| `backend/models/workflow_trigger.py`, `backend/api/triggers/routes.py` | Secret chiffré, montré une seule fois | Secret lisible en base et par l'API |
| `src/features/workflows/canvas/dialogs/TriggerDialog.tsx` | Secret affiché après régénération seulement | Suite de la ligne précédente |
| `backend/main.py` | Intergiciel de taille et d'en-têtes | T4.13 |

## Avis `google-adk` et contrôle des outils sous ADK

| Fichier | Modification | Raison |
|---|---|---|
| `backend/requirements.txt` | `google-adk` 2.x ; `mcp` déclaré | CVE-2026-18236 |
| `backend/core/runtimes/adk_runtime.py` | Outils enveloppés (`egen.tools.guarded`) | **Droits, approbation et simulation étaient contournés** |
