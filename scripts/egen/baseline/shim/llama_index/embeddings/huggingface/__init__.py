# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Cale de test : remplace le modèle d'embeddings HuggingFace quand `sentence-transformers` n'est pas installé.

À utiliser uniquement dans un environnement de test limité en disque (voir docs/egen/rapports/baseline.md).
Ne jamais l'utiliser en production : les vecteurs produits sont factices.
"""

from llama_index.core.embeddings import MockEmbedding


class HuggingFaceEmbedding(MockEmbedding):
    def __init__(self, model_name=None, **kwargs):
        super().__init__(embed_dim=384)
