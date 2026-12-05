from __future__ import annotations

import ast
import operator
import re
from datetime import UTC, datetime
from typing import ClassVar

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MAX_EXPRESSION_LENGTH = 200
_MAX_EXPONENT = 10000


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > _MAX_EXPONENT:
            raise ValueError("exponent too large")
        return _BIN_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("unsupported expression")


def calculator(text: str = "") -> str:
    """Evaluate a basic arithmetic expression such as '12 * (3 + 4)'."""
    expression = (text or "").strip()
    if not expression:
        return "error: provide an arithmetic expression, e.g. calculator('12 * (3 + 4)')"
    if len(expression) > _MAX_EXPRESSION_LENGTH:
        return "error: expression too long"
    try:
        result = _eval_node(ast.parse(expression, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as exc:
        return f"error: {exc}"
    return str(result)


def text_stats(text: str = "") -> str:
    """Report character, word, and sentence counts for the given text."""
    content = text or ""
    words = len(content.split())
    sentences = len(re.findall(r"[^.!?\n]+[.!?]+", content)) or (1 if content.strip() else 0)
    return f"characters: {len(content)}, words: {words}, sentences: {sentences}"


def current_time(text: str = "") -> str:
    """Return the current UTC time in ISO 8601 format."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def slugify(text: str = "") -> str:
    """Convert text into a lowercase URL-friendly slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug or "error: no slug characters in input"


class Plugin:
    manifest: ClassVar[dict[str, str]] = {
        "id": "tool_calling_plugin",
        "name": "Tool Calling Plugin",
        "version": "1.0.0",
        "description": "Registers model-callable tools (calculator, text_stats, current_time, slugify) via context.register_tool.",
    }

    def __init__(self) -> None:
        self._context = None
        self._panel = None

    def activate(self, context) -> None:
        self._context = context
        tools = {
            "calculator": calculator,
            "text_stats": text_stats,
            "current_time": current_time,
            "slugify": slugify,
        }
        for name, handler in tools.items():
            context.register_tool(name, handler)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.addWidget(QLabel("Tool Calling Plugin registered tools:"))
        for name, handler in tools.items():
            layout.addWidget(QLabel(f"- {name}: {handler.__doc__.strip()}"))
        self._panel = panel
        context.add_panel("Tool Calling Plugin", panel)

    def deactivate(self) -> None:
        self._panel = None
        self._context = None
