# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Enveloppe pour les moteurs qui appellent la fonction d'un outil **directement** (Google ADK).

Les contrôles (droits, approbation, simulation) sont des rappels déclenchés par ``BaseTool.invoke``/``ainvoke`` : un
appel direct à ``_run`` les saute. L'enveloppe repasse par ce chemin.
"""

from __future__ import annotations

import inspect
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool, ToolException


def guarded(tool: BaseTool) -> StructuredTool:
    async def run(**arguments: Any) -> Any:
        try:
            return await tool.ainvoke(arguments)
        except ToolException as exc:  # refus ou erreur métier : rendu au modèle, l'exécution continue
            return f"Error: {exc}"

    # ADK ne transmet que les arguments présents dans la signature : reproduire celle de l'outil.
    schema = tool.get_input_schema().model_json_schema()
    required = set(schema.get("required", []))
    run.__signature__ = inspect.Signature([
        inspect.Parameter(name, inspect.Parameter.KEYWORD_ONLY,
                          default=inspect.Parameter.empty if name in required else None, annotation=Any)
        for name in tool.args
    ])
    return StructuredTool(
        name=tool.name, description=tool.description, args_schema=tool.args_schema or tool.get_input_schema(),
        coroutine=run, return_direct=tool.return_direct,
    )
