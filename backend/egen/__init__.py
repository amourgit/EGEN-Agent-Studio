# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Code propre à EGEN Agent Studio (couche agent).

Tout ce qui est ajouté par le fork au backend vit ici, isolé du code issu de LangConfig
(voir docs/egen/02-ARCHITECTURE-CIBLE.md, section 6). Sous-paquets prévus au fil du plan :
bootstrap, config, identity, authorization, egress, events, delivery, gateway, tools,
definitions, connectors.
"""

from egen.crypto.redaction import install_log_redaction

install_log_redaction()  # avant tout journal (T4.9)
