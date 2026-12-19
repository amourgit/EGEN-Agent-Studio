# Licence, attribution et en-têtes de fichiers

| | |
|---|---|
| **Statut** | Règles en vigueur depuis T0.2 |
| **Décision associée** | ADR-021 dans [06-DECISIONS-ARCHITECTURE.md](../06-DECISIONS-ARCHITECTURE.md) |
| **Contrôle automatique** | `scripts/egen/check_license_integrity.py` (exécuté par `.github/workflows/egen-compliance.yml`) |

## Les quatre règles

1. **`LICENSE` ne change jamais.** C'est la licence MIT de LangConfig, avec la mention `Copyright (c) 2025 Cade Russell (Ghost Peony)`.
2. **Les en-têtes des fichiers issus de LangConfig ne sont jamais supprimés ni modifiés.** Même si on modifie fortement le fichier.
3. **`NOTICE` reste à la racine** et cite LangConfig, son auteur et le commit de base. Il est copié dans les images de conteneurs (T2.2).
4. **Tout nouveau fichier de code dans les dossiers propres au fork porte l'en-tête CIVITAS.** Dossiers concernés : `backend/egen/`, `src/egen/`, `scripts/egen/`, `sdk/`.

## En-têtes à utiliser pour les nouveaux fichiers

Python :
```python
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
```

TypeScript / JavaScript :
```ts
/**
 * Copyright (c) 2026 CIVITAS. Tous droits réservés.
 *
 * Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
 * à LangConfig (MIT) dont le projet est dérivé.
 */
```

YAML, shell, Dockerfile : même texte en commentaires `#`.

L'année est celle de la création du fichier. Le titulaire (`CIVITAS`) est écrit en un seul endroit de référence : cette page et `NOTICE`. Pour le changer, modifier ces deux fichiers, le motif du script de contrôle (`EGEN_HEADER`) et le gabarit ci-dessus.

## Quand on modifie un fichier issu de LangConfig

- On **garde** son en-tête tel quel et on **n'y ajoute pas** d'en-tête CIVITAS.
- On note la modification dans [../rapports/modifications-amont.md](../rapports/modifications-amont.md).
- Les parties ajoutées dans ce fichier restent soumises à la licence du fichier d'origine ; pour des développements importants, les mettre plutôt dans un fichier nouveau sous `backend/egen/` ou `src/egen/`.

## Piège à éviter : `scripts/add_license_headers.py`

Ce script de l'amont ajoute un en-tête « Cade Russell » à tout fichier de code qui n'en a pas. **Ne jamais le lancer sur ce dépôt** : il attribuerait faussement nos nouveaux fichiers à l'auteur d'origine. Les en-têtes des nouveaux fichiers s'écrivent avec les gabarits ci-dessus.

## Utiliser le contrôle

```
git fetch --tags
python scripts/egen/check_license_integrity.py              # contrôle le dépôt
python scripts/egen/check_license_integrity.py --self-test  # vérifie que le contrôle détecte bien les anomalies
```

Code de sortie : `0` conforme, `1` anomalie détectée (le détail est affiché), `2` étiquette de base introuvable.

Ce que le contrôle ne fait pas : il ne juge pas la licence des bibliothèques tierces (voir T0.6) et ne remplace pas la validation par un juriste.
