# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Évaluateur d'expressions de workflow à liste blanche : remplace ``eval``.

Aucune syntaxe n'est admise par défaut. Attributs : lecture de quelques champs de message seulement ; méthodes :
quelques méthodes sans effet des types de base.
"""

from __future__ import annotations

import ast
import operator
from collections.abc import Mapping
from typing import Any

MAX_LENGTH = 500
MAX_NODES = 100
MAX_SEQUENCE = 100_000

FUNCTIONS = {f.__name__: f for f in (len, str, int, float, bool, list, dict, abs, min, max, sum)}
METHODS = {
    dict: {"get", "keys", "values", "items"},
    str: {"lower", "upper", "strip", "startswith", "endswith", "split", "count", "find"},
    list: {"count", "index"},
    tuple: {"count", "index"},
}
ATTRIBUTES = {"content", "type", "name"}
_BINARY = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
}
_UNARY = {ast.Not: operator.not_, ast.USub: operator.neg, ast.UAdd: operator.pos}
_COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt,
    ast.GtE: operator.ge, ast.Is: operator.is_, ast.IsNot: operator.is_not,
    ast.In: lambda a, b: a in b, ast.NotIn: lambda a, b: a not in b,
}
_ALLOWED_NODES = (
    ast.Expression, ast.Constant, ast.Name, ast.Load, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.BinOp,
    ast.Compare, ast.Call, ast.Attribute, ast.Subscript, ast.Slice, ast.IfExp, ast.List, ast.Tuple, ast.Dict, ast.Set,
    *_BINARY, *_UNARY, *_COMPARE,
)


class ExpressionError(ValueError):
    pass


def parse_expression(source: str, names: set[str]) -> ast.Expression:
    """Analyse et contrôle statique : toute construction hors liste est refusée."""
    if not isinstance(source, str) or len(source) > MAX_LENGTH:
        raise ExpressionError("expression absente ou trop longue")
    try:
        tree = ast.parse(source.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        raise ExpressionError("syntaxe invalide") from None
    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_NODES:
        raise ExpressionError("expression trop complexe")
    called = set()
    for node in nodes:
        if not isinstance(node, _ALLOWED_NODES):
            raise ExpressionError(f"construction interdite : {type(node).__name__}")
        if isinstance(node, ast.Call):
            if node.keywords:
                raise ExpressionError("arguments nommés interdits")
            func = node.func
            if isinstance(func, ast.Name) and func.id in FUNCTIONS:
                called.add(id(func))
            elif isinstance(func, ast.Attribute) and any(func.attr in m for m in METHODS.values()):
                called.add(id(func))
            else:
                raise ExpressionError("appel interdit")
    for node in nodes:
        if isinstance(node, ast.Name) and id(node) not in called and node.id not in names:
            raise ExpressionError(f"nom inconnu : {node.id}")
        if isinstance(node, ast.Attribute) and id(node) not in called and node.attr not in ATTRIBUTES:
            raise ExpressionError(f"attribut interdit : {node.attr}")
    return tree


def _bounded(value: Any) -> Any:
    if isinstance(value, (str, list, tuple)) and len(value) > MAX_SEQUENCE:
        raise ExpressionError("résultat trop grand")
    if type(value) is int and value.bit_length() > 4096:
        raise ExpressionError("nombre trop grand")
    return value


def evaluate(source: str, variables: Mapping[str, Any]) -> Any:
    tree = parse_expression(source, set(variables))

    def run(node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return variables[node.id]
        if isinstance(node, ast.BoolOp):
            result = run(node.values[0])
            for value in node.values[1:]:
                if isinstance(node.op, ast.And) != bool(result):
                    break
                result = run(value)
            return result
        if isinstance(node, ast.UnaryOp):
            return _UNARY[type(node.op)](run(node.operand))
        if isinstance(node, ast.BinOp):
            left, right = run(node.left), run(node.right)
            if isinstance(node.op, ast.Mod) and isinstance(left, (str, bytes)):
                raise ExpressionError("formatage de texte interdit")
            if isinstance(node.op, ast.Mult) and any(isinstance(v, (str, bytes, list, tuple)) for v in (left, right)):
                raise ExpressionError("répétition de séquence interdite")
            return _bounded(_BINARY[type(node.op)](left, right))
        if isinstance(node, ast.Compare):
            left = run(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = run(comparator)
                if not _COMPARE[type(op)](left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            return run(node.body) if run(node.test) else run(node.orelse)
        if isinstance(node, ast.Subscript):
            return run(node.value)[run(node.slice)]
        if isinstance(node, ast.Slice):
            return slice(*(None if p is None else run(p) for p in (node.lower, node.upper, node.step)))
        if isinstance(node, ast.List):
            return [run(e) for e in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(run(e) for e in node.elts)
        if isinstance(node, ast.Set):
            return {run(e) for e in node.elts}
        if isinstance(node, ast.Dict):
            if any(k is None for k in node.keys):
                raise ExpressionError("décomposition interdite")
            return {run(k): run(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Attribute):
            target = run(node.value)
            if isinstance(target, dict):
                return target[node.attr]
            value = getattr(target, node.attr, None)
            if value is not None and not isinstance(value, (str, int, float, bool, list, dict)):
                raise ExpressionError("attribut de type non admis")
            return value
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                function = FUNCTIONS[node.func.id]
            else:
                target = run(node.func.value)
                kind = next((k for k in METHODS if isinstance(target, k)), None)
                if kind is None or node.func.attr not in METHODS[kind]:
                    raise ExpressionError("méthode interdite pour ce type")
                function = getattr(kind, node.func.attr).__get__(target)
            return _bounded(function(*[run(a) for a in node.args]))
        raise ExpressionError("construction interdite")

    return run(tree.body)
