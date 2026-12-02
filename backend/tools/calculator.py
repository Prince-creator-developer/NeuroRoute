"""
Calculator Tool — evaluates safe mathematical expressions
Optionally delegates to WolframAlpha for symbolic math.
"""
from __future__ import annotations
import os, re, ast, operator as op


SAFE_OPS = {
    ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul,
    ast.Div: op.truediv, ast.Pow: op.pow, ast.USub: op.neg,
}


def _safe_eval(expr: str) -> str:
    """Evaluate a mathematical expression safely."""
    try:
        tree = ast.parse(expr.strip(), mode="eval")
        result = _eval_node(tree.body)
        return str(round(result, 6))
    except Exception as e:
        return f"[Calc error: {e}]"


def _eval_node(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp):
        return SAFE_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp):
        return SAFE_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"Unsupported: {type(node)}")


def _extract_expression(query: str) -> str:
    """Pull out a math expression from natural language."""
    patterns = [
        r"(?:calculate|compute|evaluate|what is|=)\s*([\d\s\+\-\*\/\^\(\)\.]+)",
        r"([\d\s\+\-\*\/\^\(\)\.]{3,})",
    ]
    for pat in patterns:
        m = re.search(pat, query, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return ""


async def run(query: str, ctx: dict, params: dict, model_id: str) -> tuple[str, int, float]:
    expr   = _extract_expression(query)
    result = _safe_eval(expr) if expr else "[No math expression detected]"
    return f"Expression: {expr}\nResult: {result}", 0, 0.0
