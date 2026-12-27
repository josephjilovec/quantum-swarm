"""Constrained integer/boolean expression language.

Candidate text is parsed, then interpreted by allowlisted operations. It is
never compiled, imported, executed, or passed to a shell.
"""
from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from typing import Mapping

Scalar = int | bool
MAX_SOURCE = 512
MAX_NODES = 64
MAX_DEPTH = 12
MAX_VALUE = 10**12
MAX_INPUT = 10**9
FUNCTIONS = {"abs", "min", "max"}
BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
           ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}


class ExpressionError(ValueError):
    """Invalid or out-of-budget expression."""


def scalar(value: object, bound: int = MAX_VALUE) -> Scalar:
    if type(value) is bool:
        return value
    if type(value) is not int or abs(value) > bound:
        raise ExpressionError("Only bounded integers and booleans are permitted")
    return value


def integer(value: Scalar) -> int:
    if type(value) is not int:
        raise ExpressionError("Arithmetic requires integers")
    return value


def boolean(value: Scalar) -> bool:
    if type(value) is not bool:
        raise ExpressionError("Conditions require booleans")
    return value


@dataclass(frozen=True)
class Expression:
    source: str
    tree: ast.expr
    variables: tuple[str, ...]
    complexity: int

    @classmethod
    def parse(cls, source: str, variables: tuple[str, ...]) -> Expression:
        if not isinstance(source, str) or not source.strip() or len(source) > MAX_SOURCE:
            raise ExpressionError("Candidate must be a nonempty expression of at most 512 characters")
        try:
            root = ast.parse(source.strip(), mode="eval").body
        except (SyntaxError, RecursionError, ValueError) as exc:
            raise ExpressionError("Expected one valid expression") from exc
        allowed = set(variables)
        count = 0

        def check(node: ast.expr, depth: int = 1) -> None:
            nonlocal count
            count += 1
            if depth > MAX_DEPTH or count > MAX_NODES:
                raise ExpressionError("Expression exceeds structural limits")
            children: list[ast.expr]
            if isinstance(node, ast.Constant):
                scalar(node.value)
                children = []
            elif isinstance(node, ast.Name) and node.id in allowed:
                children = []
            elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
                children = [node.left, node.right]
            elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub, ast.Not):
                children = [node.operand]
            elif isinstance(node, ast.Compare) and all(type(op) in COMPARE for op in node.ops):
                children = [node.left, *node.comparators]
            elif isinstance(node, ast.BoolOp) and type(node.op) in (ast.And, ast.Or):
                children = list(node.values)
            elif isinstance(node, ast.IfExp):
                children = [node.test, node.body, node.orelse]
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id in FUNCTIONS and not node.keywords
                  and (len(node.args) == 1 if node.func.id == "abs" else 2 <= len(node.args) <= 4)):
                children = list(node.args)
            else:
                raise ExpressionError(f"Unsupported expression construct: {type(node).__name__}")
            for child in children:
                check(child, depth + 1)

        check(root)
        return cls(ast.unparse(root), root, variables, count)

    def evaluate(self, values: Mapping[str, Scalar]) -> Scalar:
        if set(values) != set(self.variables):
            raise ExpressionError("Inputs do not match the task's variables")
        inputs = {key: scalar(value, MAX_INPUT) for key, value in values.items()}

        def visit(node: ast.expr) -> Scalar:
            if isinstance(node, ast.Constant):
                return scalar(node.value)
            if isinstance(node, ast.Name):
                return inputs[node.id]
            if isinstance(node, ast.BinOp):
                left, right = integer(visit(node.left)), integer(visit(node.right))
                return scalar(BINARY[type(node.op)](left, right))
            if isinstance(node, ast.UnaryOp):
                value = visit(node.operand)
                if isinstance(node.op, ast.Not):
                    return not boolean(value)
                return scalar(-integer(value) if isinstance(node.op, ast.USub) else integer(value))
            if isinstance(node, ast.IfExp):
                return visit(node.body if boolean(visit(node.test)) else node.orelse)
            if isinstance(node, ast.Compare):
                left = visit(node.left)
                for op, child in zip(node.ops, node.comparators):
                    right = visit(child)
                    if type(left) is not type(right):
                        raise ExpressionError("Comparison requires matching types")
                    if not COMPARE[type(op)](left, right):
                        return False
                    left = right
                return True
            if isinstance(node, ast.BoolOp):
                for child in node.values:
                    value = boolean(visit(child))
                    if isinstance(node.op, ast.And) and not value:
                        return False
                    if isinstance(node.op, ast.Or) and value:
                        return True
                return isinstance(node.op, ast.And)
            if isinstance(node, ast.Call):
                args = [integer(visit(child)) for child in node.args]
                fn = {"abs": abs, "min": min, "max": max}[node.func.id]
                return scalar(fn(args[0]) if node.func.id == "abs" else fn(args))
            raise ExpressionError("Unexpected expression construct")

        try:
            return scalar(visit(self.tree))
        except (ArithmeticError, KeyError, TypeError) as exc:
            raise ExpressionError("Expression could not be evaluated for these inputs") from exc
