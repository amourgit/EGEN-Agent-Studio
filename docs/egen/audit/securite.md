# Audit de sécurité de la base de référence (T1.6)

| | |
|---|---|
| **Date** | 20 décembre 2026 |
| **Base examinée** | `eb786cf` |
| **Méthode** | Lecture du code de sécurité (chiffrement, journal d'audit, limiteur de débit, webhooks, routes d'expérimentation, exécuteur) et expériences ciblées. **Aucun essai d'attaque** n'a été mené contre une instance. |
| **Référence** | Modèle de menaces de [05-SECURITE.md](../05-SECURITE.md), enrichi ici de trois menaces (M19 à M21) |
| **États** | **Constaté** : observé dans le code ou lors d'un essai · **Partiel** : une protection existe mais incomplète · **Aucun** : aucune protection · **Sans objet** : la fonction n'existe pas encore |

## 1. État des 21 menaces

| # | Menace | État constaté | Preuve | Tâche |
|---|---|---|---|---|
| M1 | Appel anonyme à l'API | **Constaté**, critique | 0 route sur 295 exige une authentification (`audit/backend.md`) | T4.1–T4.3 |
| M2 | Jeton volé ou trop puissant | **Sans objet** | Il n'existe aucun jeton ; sera créé par T4.1 | T4.1, T4.4 |
| M3 | Injection de consignes par le contenu d'un outil | **Partiel** | Un middleware de masquage des données personnelles existe ; aucune distinction « contenu non fiable » dans les consignes | T4.11 |
| M4 | Détournement vers des services internes (SSRF) | **Partiel** | `public_http` ne protège que `web_fetch` et `http_request` ; gabarits d'outils, MCP, `generate_image` non protégés (`audit/outils.md` §3) | T4.7 |
| M5 | Exécution de commandes locales | **Partiel** | MCP par `npx -y`, 6 appels `git`, harnais Codex (celui-ci **fermé par défaut** : routes expérimentales désactivées et limitées à la boucle locale) ; aucun bac à sable | T4.8 |
| M6 | Sortie du répertoire de travail | **Constaté**, critique | `read_file`, `ls`, `glob`, `grep` lisent tout le système de fichiers du serveur ; en revanche les routes de l'espace de travail (`api/workspace`) résolvent le chemin (liens symboliques compris) et refusent la sortie | T4.8 |
| M7 | Fuite de secrets | **Partiel** | Les clés de fournisseurs sont chiffrées et renvoyées **masquées** ; jetons OAuth chiffrés ; aucun journal de valeur de secret repéré (balayage par mots-clés, non exhaustif). Mais `webhook_secret` est stocké en clair et **renvoyé par l'API** (M19) | T4.9 |
| M8 | Webhook entrant falsifié ou rejoué | **Constaté**, haute | Signature **facultative** (`require_signature: False` par défaut), aucun horodatage ni protection contre le rejeu ; le secret est lisible par l'API (M19) | T4.12 |
| M9 | Webhook sortant falsifié | **Sans objet** | Aucun webhook sortant | T5.7 |
| M10 | Exécution emballée (boucle, coût) | **Partiel** | Limites de jetons et de récursion configurables dans la fabrique d'agents ; pas de budget de coût, d'échéance globale ni d'interrupteur général constatés | T3.9 |
| M11 | Action destructrice non validée | **Constaté** | Approbation forcée pour 2 outils seulement (`langconfig_apply_draft`, `codex_run_task`) | T4.6 |
| M12 | Falsification du journal d'audit | **Constaté** : le journal n'est **jamais écrit** | `services/audit_service.py` n'est importé par aucun module (seule une phrase d'exemple dans `models/audit_log.py` le cite) : la table `audit_logs` reste vide | T4.10 |
| M13 | Chaîne d'approvisionnement | **Partiel** | Audits en CI ; 14 avis ouverts avant T0.10 (traités) ; verrouillage ajouté (T0.8) ; `npx -y` sans version à l'exécution | T0.8, T2.10 |
| M14 | Déni de service | **Constaté** | Limiteur de débit contournable (M20) ; `calculator` sans plafond d'exposant ; tailles de téléversement non vérifiées | T3.6, T4.13 |
| M15 | Fuite vers un fournisseur de modèle | **Constaté** | Embeddings vers `api.openai.com` dès qu'une clé existe, même avec `OPENAI_BASE_URL` (`audit/rag-memoire.md` RM-5) | T7.3, T7.5 |
| M16 | Cloisonnement insuffisant des données | **Aucun** | Aucune table ne porte d'acteur ni d'espace ; mémoire, vecteurs et fichiers sans isolation (`audit/rag-memoire.md` RM-9) | T4.5 |
| M17 | Double exécution après reprise | **Sans objet** | Aucune reprise n'existe (`audit/moteur.md` Q1) ; le risque naîtra avec T3.4 | T3.4, T6.3 |
| M18 | `eval` d'expressions de workflow | **Constaté**, **critique** | 3 appels `eval(expr, {"__builtins__": {}}, …)` (`executor.py` lignes 2876 et 2960, `codegen/langgraph.py` ligne 324). **Démonstration** : avec des « builtins » vides, une expression atteint la classe `subprocess.Popen` par `().__class__.__mro__[1].__subclasses__()`. Les définitions de workflow arrivent par l'API non authentifiée : **exécution de code à distance sans authentification** (non démontrée de bout en bout, volontairement) | T4.8 |
| **M19** | Secrets lisibles par l'API | **Constaté**, haute | `webhook_secret` en clair en base (`String(64)`), renvoyé dans les réponses de `/api/triggers` ; avec M1 n'importe qui peut lire le secret puis forger des appels | T4.9, T4.12 |
| **M20** | Limiteur de débit contournable | **Constaté**, moyenne | L'adresse du client est prise dans `X-Forwarded-For` ou `X-Real-IP`, **en-têtes fournis par le client** : changer l'en-tête à chaque requête contourne la limite et gonfle la mémoire (`request_history` indexé par chaîne arbitraire) | T3.6 |
| **M21** | Clé de chiffrement faible par défaut | **Constaté**, haute | `ENVIRONMENT` vaut `development` s'il est absent ; dans ce cas une clé **par défaut publique** chiffre les secrets avec un avertissement seulement. Sel fixe (`langconfig_salt`), une seule clé, aucune rotation. En `production`, l'absence de clé interrompt le démarrage (bon comportement) | T4.9, T2.6 |

## 2. Éléments de sécurité satisfaisants (à conserver)
- **Routes expérimentales fermées par défaut** (`api/experimental_local.py`) : `hermes`, `codex` et `platform_brain` exigent `ENABLE_EXPERIMENTAL_LOCAL_APIS=true` **et** un appelant en boucle locale ; refus par défaut (403). *Correction de mon audit du backend : la route de lancement de Codex n'est pas exposée par défaut.*
- Clés de fournisseurs et jetons OAuth **chiffrés** avec Fernet (clé dérivée par PBKDF2, 100 000 itérations) ; l'API renvoie les clés **masquées**.
- Refus de démarrer en `production` sans clé de chiffrement propre.
- `calculator` : évaluation par arbre syntaxique avec liste blanche.
- Comparaison de signature de webhook en **temps constant** (`hmac.compare_digest`).
- Espace de travail : résolution de chemin et vérification d'appartenance (`api/workspace`).
- CORS limité aux adresses locales du développement, avec liste explicite d'en-têtes.

## 3. Constats détaillés non repris ailleurs

| # | Constat | Tâche |
|---|---|---|
| S-1 | `ENVIRONMENT` par défaut `development` : un déploiement qui oublie la variable bascule en mode permissif sans le dire. La plateforme devra **refuser de démarrer** sans valeur explicite | T2.6, T4.2 |
| S-2 | `AuditLog` possède un modèle riche (17 colonnes) et des fonctions prêtes (`audit_log`, `audit_log_sync`, `get_audit_logs`) : le travail de T4.10 est de les **appeler** et d'y ajouter le chaînage, pas de repartir de zéro | T4.10 |
| S-3 | Les routes `GET /api/settings/api-keys` et `POST /api/settings/reset` sont ouvertes (R2 du backend) | T4.3 |
| S-4 | CORS : `allow_credentials=True` avec une liste d'origines locales ; la liste est en dur dans `main.py` | T4.2, T4.13 |
| S-5 | Pas d'en-têtes de sécurité (CSP, HSTS, X-Content-Type-Options…) constatés | T4.13 |

## 4. Ce que cet audit change dans le plan

| Tâche | Changement |
|---|---|
| T4.8 | Priorité de **toute la phase P4** : M18 (exécution de code) et M6 (lecture de fichiers) passent avant les autres durcissements |
| T4.10 | S'appuie sur le service d'audit existant (jamais appelé) |
| T4.12 | Signature **obligatoire** par défaut, secret jamais renvoyé par l'API (seulement à la création et à la régénération), horodatage |
| T3.6 | La clé du limiteur ne doit plus venir d'un en-tête non fiable : adresse de la connexion, ou jeton une fois T4.3 en place ; liste de proxys de confiance configurable |
| T4.9 | Salage propre par installation, clés versionnées, interdiction de la clé par défaut hors développement explicite |

## 5. Limites de cet audit
- Pas d'essai d'attaque de bout en bout ; M18 est démontré par raisonnement et par une expérience locale sur la protection de `eval`, pas par un workflow malveillant exécuté.
- Le balayage de fuite de secrets dans les journaux est un balayage par mots-clés, pas une analyse de flux.
- Les tailles maximales de requêtes et de téléversements n'ont pas été mesurées.
- Le comportement derrière un proxy inverse réel n'a pas été examiné.
