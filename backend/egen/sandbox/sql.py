# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Gabarits SQL : les valeurs deviennent des **paramètres liés**, jamais du texte de requête."""

from __future__ import annotations

import re
from typing import Any

_PLACEHOLDER = re.compile(r"\{\{|\}\}|'\{(\w+)\}'|\"\{(\w+)\}\"|\{(\w+)\}")


def bind(template: str, values: dict[str, Any], style: str) -> tuple[str, list[Any]]:
    """``style`` : ``numeric`` (``$1``, asyncpg) ou ``format`` (``%s``, aiomysql).

    Un paramètre ne peut pas désigner une table ou une colonne : la base le refusera, c'est voulu.
    """
    if style == "format":
        template = template.replace("%", "%%")
    arguments: list[Any] = []

    def replace(match: re.Match[str]) -> str:
        if match.group(0) in ("{{", "}}"):
            return match.group(0)[0]
        name = match.group(1) or match.group(2) or match.group(3)
        if name not in values:
            raise ValueError(f"missing query parameter: {name}")
        arguments.append(values[name])
        return f"${len(arguments)}" if style == "numeric" else "%s"

    return _PLACEHOLDER.sub(replace, template), arguments
