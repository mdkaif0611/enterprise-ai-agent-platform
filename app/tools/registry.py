import ast
import operator
from typing import Any, Callable

import httpx
import logging

logger = logging.getLogger(__name__)


def document_search(query: str) -> dict[str, Any]:
    # Lazy import keeps calculator/unit tests independent from the embedding model.
    from app.rag.store import document_store

    return {"results": document_store.search(query)}


def calculator(expression: str) -> dict[str, Any]:
    """Evaluate a deliberately small arithmetic grammar without using eval()."""
    if len(expression) > 200:
        raise ValueError("Expression is too long.")

    allowed = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
        ast.Mod: operator.mod,
    }

    def evaluate(node, depth: int = 0):
        if depth > 20:
            raise ValueError("Expression is too deeply nested.")
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            if abs(node.value) > 1e12:
                raise ValueError("Numeric literal exceeds the supported range.")
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in allowed:
            left = evaluate(node.left, depth + 1)
            right = evaluate(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and abs(right) > 8:
                raise ValueError("Exponent is outside the supported range.")
            result = allowed[type(node.op)](left, right)
            if isinstance(result, (int, float)) and abs(result) > 1e15:
                raise ValueError("Calculation result exceeds the supported range.")
            return result
        if isinstance(node, ast.UnaryOp) and type(node.op) in allowed:
            return allowed[type(node.op)](evaluate(node.operand, depth + 1))
        raise ValueError("Unsupported expression")

    try:
        tree = ast.parse(expression, mode="eval")
        result = evaluate(tree.body)
    except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("Invalid or unsafe arithmetic expression.") from exc
    return {"expression": expression, "result": result}


async def research(query: str) -> dict[str, Any]:
    """Fetch a concise public-information abstract with bounded network time."""
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(10.0, connect=3.0),
            headers={"User-Agent": "EnterpriseAgentPlatform/1.0"},
        ) as client:
            response = await client.get(
                "https://api.duckduckgo.com/",
                params={"q": query, "format": "json", "no_html": 1, "skip_disambig": 1},
            )
            response.raise_for_status()
            data = response.json()

        abstract = data.get("AbstractText", "")
        source = data.get("AbstractURL", "")
        heading = data.get("Heading", "")
        if not abstract:
            for topic in data.get("RelatedTopics", []):
                if isinstance(topic, dict) and topic.get("Text"):
                    abstract = topic["Text"]
                    source = topic.get("FirstURL", "")
                    heading = abstract.split(" - ")[0]
                    break

        return {
            "abstract": abstract or "No direct research result was found for this query.",
            "source": source,
            "heading": heading or "Research Result",
        }
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("research_request_failed", error_type=type(exc).__name__)
        return {
            "abstract": "Research is temporarily unavailable. Please retry later.",
            "source": "",
            "heading": "Research Unavailable",
        }


TOOL_REGISTRY: dict[str, Callable] = {
    "document_search": document_search,
    "calculator": calculator,
    "research": research,
}
