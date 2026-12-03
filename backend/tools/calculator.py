"""
Calculator Tool — evaluates safe mathematical expressions
Supports arithmetic, exponents (^ or **), percentages (e.g. 15% of 240),
and protects against invalid syntax, division by zero, and exponent overflow.
"""
from __future__ import annotations

import ast
import operator as op
import re

SAFE_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
}


def _safe_eval(expr: str) -> str:
    """Evaluate a mathematical expression safely."""
    try:
        normalized = expr.strip().replace("^", "**").replace(",", "")
        tree = ast.parse(normalized, mode="eval")
        result = _eval_node(tree.body)
        if isinstance(result, float):
            return str(round(result, 6))
        return str(result)
    except ZeroDivisionError:
        return "[Calc error: division by zero]"
    except Exception as e:
        return f"[Calc error: {e}]"


def _eval_node(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent too large")
        return SAFE_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp):
        return SAFE_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"Unsupported: {type(node).__name__}")


def _extract_expression(query: str) -> str:
    """Pull out a math expression from natural language."""
    # Support "15% of 240" or "5 percent of 10000"
    pct_match = re.search(
        r"(\d+(?:\.\d+)?)\s*(?:%|percent)\s+of\s+(\$?\d[\d,]*(?:\.\d+)?)",
        query,
        re.IGNORECASE,
    )
    if pct_match:
        pct = pct_match.group(1)
        base = pct_match.group(2).replace("$", "").replace(",", "")
        return f"({pct} / 100) * {base}"

    patterns = [
        r"(?:calculate|compute|evaluate|what is|=)\s*([\(\)\d\s\+\-\*\/\^\.\,]+)",
        r"(\d[\d\s\+\-\*\/\^\(\)\.,]*[\+\-\*\/\^][\d\s\+\-\*\/\^\(\)\.,]*\d)",
    ]
    for pat in patterns:
        m = re.search(pat, query, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            if re.search(r"\d", candidate):
                return candidate
    return ""


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    expr = _extract_expression(query)
    if not expr:
        return "[No math expression detected]", 0, 0.0
    result = _safe_eval(expr)
    return f"Expression: {expr}\nResult: {result}", 0, 0.0
