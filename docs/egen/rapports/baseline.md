# Rapport de la base de référence (T0.5)

| | |
|---|---|
| **Date** | 19 décembre 2026 |
| **Code examiné** | Commit `eb786cf` (étiquette `upstream-eb786cf`), intact : aucun fichier de l'amont n'a été modifié pour ces mesures |
| **Objet** | Installer LangConfig tel quel, dérouler toute sa suite de contrôles, consigner ce qui passe, ce qui échoue et ce qui diffère de la CI amont |
| **Rejouer** | `scripts/egen/baseline/` (voir son README) |

## 1. Environnement de mesure

| Élément | Valeur |
|---|---|
| Système | Ubuntu 24.04, exécution en tant que `root`, environ 3 Go de disque libres |
| Python | 3.12.3 (environnement virtuel) |
| Node / npm | 22.23.5 / 10.9.9 |
| PostgreSQL | 16.16 (paquet Ubuntu) + pgvector 0.6.0, port 5432 (la CI amont utilise l'image `pgvector/pgvector:pg16` sur le port 5433) |
| Docker | Absent : PostgreSQL installé directement |

## 2. Écarts avec la CI amont (à connaître pour lire les résultats)

| Écart | Raison | Conséquence |
|---|---|---|
| `sentence-transformers`, `llama-index-embeddings-huggingface` et donc PyTorch **non installés** ; `unstructured` installé sans l'extension `all-docs` | Disque insuffisant pour la pile d'apprentissage automatique (plusieurs Go) | Le test `test_embedding_compatibility` (optionnel, variable `LANGCONFIG_TEST_EMBEDDINGS`) n'a pas été exécuté ; au démarrage de l'API, une **cale d'embeddings factice** a remplacé le modèle (voir constat F3) |
| Faux fournisseur de modèle local | Pas de clé d'API ni d'Internet | Les réponses du « modèle » sont fixes ; le comportement de vrais modèles n'est pas évalué |
| `pip-audit` lancé sur l'environnement installé, pas sur la résolution complète de `requirements.txt` | Même raison de disque | 289 paquets audités, hors pile d'apprentissage automatique |

## 3. Résultats

| Contrôle | Résultat | Détail |
|---|---|---|
| `python -m ruff check .` | ✅ réussi | |
| `pip check` | ✅ réussi | Aucune dépendance cassée |
| Tests backend (`pytest`, hors `test_playwright_tools.py`, comme la CI) | ✅ **731 réussis, 10 ignorés**, 0 échec | 36,5 s. Ignorés : 2 scripts d'intégration manuels, 1 test SQLite sans `FOR UPDATE`, 1 test d'embeddings optionnel, 1 test d'API externe, etc. |
| Politique d'avis de sécurité Python (`test_python_advisory_policy.py`) | ✅ 41 réussis | |
| Audit Python (`pip-audit`, environnement installé) | ✅ aucune vulnérabilité | 289 paquets (partiel, voir §2) |
| `npm run check:interfaces` (lint, format, types) | ✅ réussi | |
| `npm run build` | ✅ réussi | 23 à 27 s ; vérification « 3D et export restent chargés à la demande » réussie |
| `npm run test:hermes` (navigateur) | ✅ **8 réussis** | 23 s, Chromium préinstallé |
| `npm audit --audit-level=low` | ❌ **échec** | 14 paquets : 4 critiques, 5 élevés, 1 modéré, 4 faibles (constat F1) |
| Démarrage de l'API | ✅ environ 10 s | 235 chemins documentés dans l'OpenAPI ; 37 tables ; révision Alembic `026_subagent_jobs` |
| Démarrage de l'interface (Vite en développement) | ✅ | Page et `src/main.tsx` servis |
| Test de fumée de bout en bout (`smoke_baseline.py`) | ✅ réussi | Création d'un agent, session de chat, **flux SSE** (3 trames, contenu attendu), création et **exécution d'un workflow** à 2 agents : `queued` puis `completed` en 2 à 4 s |

## 4. Constats

| # | Constat | Gravité | Traité par |
|---|---|---|---|
| **F1** (traité le 19 décembre par T0.10, voir [avis-securite-baseline.md](avis-securite-baseline.md)) | `npm audit` échoue sur la base : avis publiés après octobre 2026 (`vite`, `shell-quote`, `cross-spawn`, `concurrently`, `react-router`, `react-router-dom`, `dompurify`, `follow-redirects`, `source-map-js`, etc.). La CI amont échouerait donc sur ce contrôle. | Haute | T0.10 |
| **F2** | `alembic upgrade head` **échoue sur une base vide**. Le chemin d'installation neuve supporté est : créer le schéma depuis les modèles, puis marquer la révision courante (`alembic stamp head`). Le script amont le dit lui-même (la migration de base décrit un schéma antérieur). Les mises à jour, elles, passent par `upgrade head`. | Moyenne | T2.8 |
| **F3** | **Importer l'application échoue** si le modèle d'embeddings HuggingFace n'est pas installé et qu'aucune clé OpenAI n'est configurée : l'initialisation de LlamaIndex est faite à l'import. Le modèle doit donc être **présent dans l'image** et téléchargé à la construction, pas au premier lancement. | Haute (autonomie, hors ligne) | T2.2, T2.12, T7.5 |
| **F4** | `POST /api/chat/message` (variante sans flux) répond **500** : « Synchronous calls to AsyncPostgresSaver are only allowed from a different thread ». Le chemin avec flux fonctionne. L'API `/v1` devra s'appuyer sur le chemin asynchrone. | Moyenne | T1.3, T5.2 |
| **F5** | Aucun `Dockerfile` ; le Compose ne lance que PostgreSQL et Redis. | Haute | P2 |
| **F6** | Le test `test_playwright_tools.py` est exclu de la CI (script manuel nécessitant un navigateur). Le test d'embeddings est optionnel. Ces deux zones ne sont pas couvertes automatiquement. | Faible | T10.1 |
| **F7** | Le démarrage lance dans le même processus : API, 2 travailleurs de file, gestionnaire de sessions, gestionnaire MCP, points de sauvegarde LangGraph (confirmé dans les journaux d'arrêt). | Information | T2.5 |

## 5. Durées observées

| Étape | Durée |
|---|---|
| Installation Python (hors pile d'apprentissage automatique) | environ 4 minutes |
| `npm ci` | moins de 5 minutes |
| `pytest` complet | 36,5 s |
| `npm run build` | 23 à 27 s |
| `npm run test:hermes` | 23 s |
| Démarrage de l'API | environ 10 s |

## 6. Rejouer

```
# 1. Base PostgreSQL 16 avec pgvector, puis création du schéma par le chemin supporté (constat F2)
python backend/scripts/setup.py          # avec Docker, ou voir la fonction init_database sans Docker

# 2. Contrôles
python -m ruff check .
cd backend && python -m pytest --ignore=tests/test_playwright_tools.py
npm ci && npm run check:interfaces && npm run build && npm run test:hermes
npm audit --audit-level=low

# 3. Test de fumée sans Internet
export DATABASE_URL=postgresql://langconfig:langconfig_dev@localhost:5432/langconfig
scripts/egen/baseline/run_stack.sh python scripts/egen/baseline/smoke_baseline.py
```

## 7. Ce qui reste à mesurer

- `pip-audit` sur la résolution complète des dépendances, `test_embedding_compatibility` et le comportement avec le vrai modèle d'embeddings : à faire sur une machine avec plus de disque (au plus tard lors de T2.2, qui construira l'image complète).
- Comportement avec de vrais modèles de langage : hors périmètre de la base de référence.
