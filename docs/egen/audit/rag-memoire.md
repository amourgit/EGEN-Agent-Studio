# Audit du RAG et de la mémoire (T1.4)

| | |
|---|---|
| **Date** | 20 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Lecture du code (`services/llama_config.py`, `context_document_indexer.py`, `context_retrieval.py`, `api/knowledge/*`, `api/memory/*`, `api/workspace/routes.py`) et **expériences** sur la pile locale de la base de référence (voir §3) |
| **Termes** | RAG : retrouver des passages de documents pour nourrir un agent. Embedding : représentation numérique d'un texte pour chercher par le sens. Voir le [glossaire](../10-GLOSSAIRE.md). |

## 1. Schéma mental : deux chaînes d'indexation qui ne se rejoignent pas

```
CHAÎNE 1 : documents téléversés                          CHAÎNE 2 : fichiers de l'espace de travail
POST /api/rag/upload?project_id=…                        POST /api/workspace/by-path/index  (project_id)
        │                                                          │
        ▼                                                          ▼
ContextDocumentIndexer                                    découpage 1024 caractères, recouvrement 200
 (chargeurs « unstructured » : PDF, DOCX…,                         │
  découpage 1024 caractères)                                       ▼
        │                                                 table `data_data_project_index_<id>`
        ▼                                                 (UNE TABLE PAR PROJET, index HNSW)
table `data_context_documents_embeddings`                          │
(UNE TABLE POUR TOUS LES PROJETS ;                                 ▼
 le projet n'est pas une colonne,                         lue par : recherche de contexte (chat,
 seulement des métadonnées)                               workflows), outil « base vectorielle »
        │                                                 des agents, mémoire de projet
        ▼
(aucun lecteur dans le code)
```

**Autrement dit :** ce que l'utilisateur téléverse dans la vue « Knowledge » est indexé, mais **aucun code ne relit ces vecteurs**. La recherche de l'interface (`POST /api/rag/search`) interroge la chaîne 2 et ne répond que si le **projet** est marqué `ready`, ce que rien ne fait : la route d'indexation de projet est un stub (`# TODO: Implement document indexing`) qui passe le projet à `indexing` sans jamais le terminer.

## 2. Constats

| # | Constat | Gravité | Tâche |
|---|---|---|---|
| RM-1 | **La recherche RAG ne fonctionne pas dans la base.** Trois causes cumulées : (a) `/api/rag/search` exige `project.indexing_status == ready`, jamais atteint ; (b) `services/context_retrieval.py` utilise `async with SessionLocal()` (lignes 155, 196, 628) alors que `SessionLocal` est une session **synchrone** : erreur « 'Session' object does not support the asynchronous context manager protocol » (`AsyncSessionLocal` existe) ; (c) l'appelant du chat avale l'erreur dans un avertissement (« Failed to retrieve project context »). Les tests passent parce qu'ils simulent ces appels. | Haute | T7.5 |
| RM-2 | Les documents **téléversés** (chaîne 1) sont écrits dans une table **commune à tous les projets** et ne sont **lus par aucun code** | Haute | T7.5, T4.5 |
| RM-3 | Le **modèle d'embeddings est codé en dur** et dépend de la présence d'une clé OpenAI : avec clé, `text-embedding-3-large` en 1 024 dimensions (**service en ligne**) ; sans clé, `all-MiniLM-L6-v2` en 384 dimensions (modèle local, **téléchargé depuis le Hub HuggingFace au premier usage** s'il n'est pas déjà en cache). Le réglage `EMBEDDING_MODEL` (variable, base, interface) n'est **pas utilisé** par ces chaînes. | Haute (autonomie) | T7.5, T2.12 |
| RM-4 | La dimension des vecteurs est fixée à la création de la table. Ajouter ou retirer une clé OpenAI **change silencieusement la dimension** (1 024 ↔ 384) : les tables existantes deviennent incompatibles. Le modèle et sa version ne sont enregistrés nulle part. | Haute | T7.5 |
| RM-5 | Avec une clé OpenAI, les embeddings partent vers `api.openai.com` **même si `OPENAI_BASE_URL` est défini** (observé : connexion directe à `api.openai.com:443` malgré l'adresse du faux fournisseur). Le contenu des documents quitte donc la plateforme, et le mode hors ligne ne peut pas se contenter de rediriger l'adresse. | Haute (confidentialité) | T2.12, T7.3, T7.5 |
| RM-6 | L'**importation** de l'application initialise le modèle d'embeddings (`api/knowledge/rag.py` importe un objet qui appelle `ensure_initialized()` à la création) : sans modèle disponible, l'API ne démarre pas (constat F3) | Haute | T2.2, T2.12, T7.5 |
| RM-7 | Le LLM utilisé pour HyDE (reformulation des requêtes de code) pointe par défaut vers `http://litellm-proxy:4000` avec la clé par défaut `sk-proxy-master-key` et le modèle codé en dur `gpt-5.4-mini` : service inexistant dans cette installation | Moyenne | T7.5 |
| RM-8 | Réglages `CHUNK_SIZE` / `CHUNK_OVERLAP` (1000 / 200, `.env`, base et interface) **sans effet** : les découpeurs utilisent 1024 / 200 écrits dans le code | Faible | T7.5 |
| RM-9 | **Aucune notion d'acteur ni d'espace de données** dans les vecteurs : l'isolation repose seulement sur le nom de table du projet (chaîne 2) ou sur rien (chaîne 1) | Haute | T4.5, T7.4 |
| RM-10 | Mémoire : **quatre mécanismes** distincts, sans cohérence d'ensemble (voir §4) ; le magasin d'un agent profond est un `InMemoryStore` **par défaut** : il est perdu au redémarrage si le magasin PostgreSQL n'est pas disponible | Moyenne | T7.4 |

## 3. Expériences réalisées (pile locale de la base de référence)

| Expérience | Résultat |
|---|---|
| Téléverser un texte de 2 500 caractères (`/api/rag/upload`) avec embeddings locaux (cale de test) | Statut `ready`, **3 fragments**, 3 vecteurs écrits dans `data_context_documents_embeddings` |
| Interroger `/api/rag/search` sur ce projet | **0 résultat** (projet non `ready`, RM-1a) |
| Indexer un fichier de l'espace de travail (`/api/workspace/by-path/index`) | **3 fragments** écrits dans la table `data_data_project_index_<id>` (créée à la volée) |
| Lire cette table directement avec LlamaIndex (`VectorStoreIndex.from_vector_store(...).as_retriever`) | **3 fragments retrouvés** : le stockage et l'index vectoriel fonctionnent |
| Appeler `context_retriever.retrieve_context` (le chemin utilisé par le chat et les workflows) | **Échec** : erreur de session synchrone (RM-1b) |
| Téléverser avec une clé OpenAI factice et un faux fournisseur local | Les appels d'embeddings partent vers `api.openai.com` (RM-5) ; l'indexation ne se termine pas sans Internet |

Limite : les embeddings locaux de ces essais sont **factices** (cale `MockEmbedding`, vecteurs constants) pour des raisons d'espace disque : ils prouvent la plomberie (découpage, écriture, lecture) mais **pas la pertinence** de la recherche. La pertinence avec le vrai modèle est à mesurer en T7.5 (jeu de questions de référence).

## 4. Mémoire : les quatre mécanismes

| Mécanisme | Où | Portée / isolation | Durabilité |
|---|---|---|---|
| **Points de sauvegarde LangGraph** (historique de conversation et d'exécution) | PostgreSQL (`AsyncPostgresSaver`) | Par fil de conversation | Durable (si le point de sauvegarde est disponible ; repli sans mémoire sinon, constat de T1.3) |
| **Magasin clé-valeur LangGraph** (`api/knowledge/store.py`, routes `/api/workflows/{id}/memory`) | `AsyncPostgresStore`, espaces `("workflow", <id>)` | Par workflow | Durable |
| **Magasin de l'agent profond** (`StoreBackend` de `deepagent_factory.py`) | `AsyncPostgresStore` global **ou `InMemoryStore` par défaut** | Espaces choisis par l'agent | **Volatile** dans le cas par défaut |
| **Mémoires de projet** (`api/memory/*`, 5 routes) | Magasin vectoriel du projet (`get_vector_store(project_id)`) | Par projet | Durable, mais touché par RM-1 et RM-4 |

Aucun de ces mécanismes ne connaît un acteur ni un `scope_ref`.

## 5. Ce qui fonctionne et se conserve
- LlamaIndex + pgvector : écriture et lecture de vecteurs, index HNSW, une table par projet (bonne granularité d'isolation pour la chaîne 2).
- Chargeurs de documents (« unstructured ») pour PDF, DOCX et autres formats ; découpage récursif par caractères (1 024 / 200).
- Points de sauvegarde et magasin PostgreSQL de LangGraph.

## 6. Conséquences pour le plan

| Tâche | Changement |
|---|---|
| **T7.5** | Passe de « RAG via un port » à **refonte de la chaîne d'accès** : `KnowledgeRetrieverPort` ; **une seule** chaîne d'indexation et de lecture (documents téléversés et fichiers de l'espace de travail dans le même magasin, avec `scope_ref` et `project_id` en colonnes de métadonnées filtrables) ; correction de la session asynchrone ; réglage réel du modèle et de la dimension, avec **enregistrement du modèle, de sa version et de sa dimension** avec les vecteurs, détection d'incompatibilité et ré-indexation ; mesure de pertinence sur un jeu de questions de référence ; tests **sans** simulation de la couche de session |
| T2.2, T2.12 | Le modèle d'embeddings local est **embarqué dans l'image** et le cache HuggingFace est pré-rempli ; en mode hors ligne, les embeddings OpenAI sont **refusés** (RM-5) |
| T7.3 | La passerelle de modèles couvre aussi les embeddings (fournisseur, URL, dimension) |
| T4.5, T7.4 | `actor_id` et `scope_ref` portés par chaque vecteur et chaque mémoire ; mécanismes de mémoire unifiés derrière un port |
| T10.2 | Un test d'intégration « téléverser → retrouver » sur la plateforme déployée |

## 7. Limites de cet audit
- Pertinence de la recherche non mesurée (embeddings factices, voir §3).
- Les chargeurs `unstructured` (PDF, DOCX, OCR) n'ont pas été exercés : seule la pile de base de `unstructured` est installée dans l'environnement de mesure.
- Les routes `/api/memory/*` n'ont pas été exécutées (dépendent de RM-1).
