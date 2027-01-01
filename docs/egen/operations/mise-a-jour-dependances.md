# Dépendances : verrouillage et mise à jour

| | |
|---|---|
| **Statut** | Politique en vigueur depuis T0.8 |
| **Décision associée** | ADR-022 dans [06-DECISIONS-ARCHITECTURE.md](../06-DECISIONS-ARCHITECTURE.md) |
| **Outils** | `scripts/egen/lock_python.sh`, `scripts/egen/check_lock.sh`, `uv` (version `0.11.32` en CI) |

## 1. Les fichiers et leur rôle

| Fichier | Rôle | Qui le modifie |
|---|---|---|
| `backend/requirements.txt`, `backend/requirements-dev.txt` | **Intentions** : quels paquets, avec quelles bornes (hérités de LangConfig) | À la main, avec une raison |
| `backend/requirements.lock.txt`, `backend/requirements-dev.lock.txt` | **Versions exactes et empreintes** de tous les paquets, y compris indirects, identiques sur toutes les plateformes | Uniquement par `scripts/egen/lock_python.sh` |
| `package.json` / `package-lock.json` | Idem côté JavaScript | `npm install` / `npm update` seulement dans un commit de mise à jour dédié |

## 2. Installer (reproductible)

Python : `python -m pip install --require-hashes -r backend/requirements.lock.txt`
JavaScript : `npm ci` (jamais `npm install` pour une installation ordinaire).

`--require-hashes` fait refuser à `pip` tout paquet dont l'empreinte ne correspond pas : une version modifiée en amont après coup ne peut pas entrer silencieusement.

Les images de conteneurs (T2.2) s'installent **uniquement** depuis ces fichiers.

## 3. Modifier une dépendance

1. Modifier `backend/requirements.txt` (ou `package.json`) avec la raison dans le message de commit.
2. Python : `scripts/egen/lock_python.sh` (conserve les versions déjà verrouillées, ne change que ce qui est nécessaire).
3. Contrôler : `scripts/egen/check_lock.sh`, puis toute la suite de contrôles (voir `CONTRIBUTING-EGEN.md`).
4. Commiter ensemble l'intention et le verrouillage. Un verrouillage désynchronisé fait échouer la CI.

## 4. Montée de versions

| Quand | Quoi | Comment |
|---|---|---|
| **Immédiatement** | Avis de sécurité sur une dépendance utilisée (`npm audit`, `pip-audit`, avis amont) | Monter la version concernée, relancer les tests, livrer |
| **Chaque mois** | Mises à jour courantes | `scripts/egen/lock_python.sh --upgrade` (Python) et `npm update` (JavaScript) dans une branche dédiée ; lire les notes de version de `langgraph`, `deepagents`, `langchain`, `fastapi` (bornes serrées : `langgraph<1.3`, `deepagents<0.7`) ; suite complète ; fusion seulement si tout passe |
| **Sur décision** | Changement de borne majeure | Tâche du plan, avec ADR si le comportement change |

Retour arrière : annuler le commit de verrouillage (`git revert`) et réinstaller depuis le fichier précédent.

## 5. Ce que le verrouillage ne garantit pas

- Il fige les **versions**, pas leur absence de vulnérabilité : les audits (`npm audit`, `pip-audit`) restent obligatoires (T0.10, puis CI).
- Il est résolu pour Python 3.12. Une autre version de Python demande une régénération.
- Une résolution « universelle » contient des paquets propres à chaque plateforme (par exemple les bibliothèques GPU sous Linux) : l'installation complète peut être très volumineuse (plusieurs Go).

## 6. Vérification faite lors de T0.8

Voir le journal du suivi. En résumé : environnement reconstruit **uniquement** depuis le verrouillage (276 paquets installés avec vérification d'empreintes, identiques au verrou), `pip check` propre, 731 tests réussis ; régénération idempotente ; désynchronisation volontairement provoquée détectée.

## 7. Avis du 24 décembre 2026 (découverts pendant T2.2)
| Paquet | Avant → après | Raison |
|---|---|---|
| `pypdf` | 6.21.4 → 7.3.1 | CVE-2026-150312 (mémoire sur PDF piégé) |
| `transformers` | 5.16.1 → 5.25.1 | CVE-2026-145808 |
| `huggingface-hub` | 1.30.0 → 2.6.0 | exigé par `transformers` 5.25 (version majeure) |
| `sentence-transformers` | 6.0.1 → 6.3.0 | compatibilité avec `huggingface-hub` 2 |
| `unstructured` | 0.27.39 → 0.27.40 | seule version acceptant `pypdf` 7. Publiée le 20 décembre, donc récente : acceptée pour appliquer le correctif |
| `pillow` | 13.0.0 (inchangé) | CVE-2026-137940 sans correctif : exception jusqu'au 23 janvier 2027 |

Cause de la découverte tardive : `ci.yml` n'audite que `main`. Le workflow `EGEN images` audite désormais les branches `egen/**`.

## 8. Avis du 31 décembre 2026
| Paquet | Avant → après | Raison |
|---|---|---|
| `google-adk` | 1.40.0 → 2.17.1 | CVE-2026-18236 (falsification d'une confirmation d'outil), corrigée à partir de 2.5.0 |
| `watchdog` | 6.0.0 → 7.1.1 | suite de la ligne précédente |
| `mcp` | déclaré (`>=1.30,<2`) | n'arrivait que par `google-adk` 1.x alors que la plateforme en dépend |

Une quarantaine de paquets Google devenus inutiles disparaissent. **Non vérifié :** la relecture de conversations ADK enregistrées par la version 1 ; en cas d'incompatibilité, le runtime se replie sur une mémoire non durable et le journalise.
