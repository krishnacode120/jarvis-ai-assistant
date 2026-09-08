"""A small, bounded arithmetic interpreter. Never evaluates Python code."""
import ast
import math
import operator
import re

OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
             ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow}


def evaluate(expression: str) -> float:
    if len(expression) > 200:
        raise ValueError("Expression is too long (maximum 200 characters).")
    words = {"multiplied by": "*", "divided by": "/", "to the power of": "**",
             "power of": "**", "plus": "+", "minus": "-", "times": "*", "over": "/",
             "squared": "**2", "cubed": "**3", "x": "*"}
    for word, symbol in words.items():
        expression = re.sub(r"\b" + word + r"\b", symbol, expression, flags=re.I)
    expression = expression.replace("^", "**").strip()
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Use numbers, parentheses, and arithmetic operators.") from exc
    if sum(1 for _ in ast.walk(tree)) > 80:
        raise ValueError("Expression is too complex.")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            result = node.value
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = visit(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponents must be between -100 and 100.")
            result = OPERATORS[type(node.op)](left, right)
        else:
            raise ValueError("Only numbers and arithmetic operators are supported.")
        if isinstance(result, complex) or not math.isfinite(result) or abs(result) > 1e100:
            raise ValueError("Result is outside the supported range.")
        return result

    return visit(tree.body)
