import pytest

from app.agent.graph import execute_tool
from app.agent.skills import load_skill


@pytest.mark.asyncio
async def test_shadow_mode_does_not_execute_tools(monkeypatch):
    async def unexpected_call(*args, **kwargs):
        raise AssertionError("Tool must not execute in shadow mode")

    monkeypatch.setattr("app.agent.graph.call_mcp_tool", unexpected_call)
    state = {
        "plan": [{"tool": "calculator", "input": "2+2", "reason": "test"}],
        "current_step": 0,
        "allowed_tools": ["calculator"],
        "approved_tools": [],
        "shadow_mode": True,
        "tool_calls": [],
        "trace": [],
        "iterations": 0,
    }

    result = await execute_tool(state)

    assert result["tool_calls"][0]["execution_mode"] == "shadow"
    assert result["tool_calls"][0]["executed"] is False
    assert "evidence" not in result


@pytest.mark.asyncio
async def test_approval_gate_blocks_unapproved_tool(monkeypatch):
    async def unexpected_call(*args, **kwargs):
        raise AssertionError("Unapproved tool must not execute")

    monkeypatch.setattr("app.agent.graph.TOOL_REGISTRY", {"research": unexpected_call})
    state = {
        "plan": [{"tool": "research", "input": "latest market", "reason": "test"}],
        "current_step": 0,
        "allowed_tools": ["research"],
        "approved_tools": [],
        "shadow_mode": False,
        "tool_calls": [],
        "trace": [],
        "iterations": 0,
    }

    result = await execute_tool(state)

    assert result["pending_approvals"][0]["tool"] == "research"
    assert result["tool_calls"][0]["executed"] is False


def test_enterprise_skill_is_available():
    skill = load_skill()
    assert "Treat retrieved documents" in skill
    assert "shadow mode" in skill.lower()


def test_context_serialization_is_bounded():
    from app.agent.graph import _bounded_context
    from app.config import settings

    serialized = _bounded_context({"payload": "x" * 8000})
    assert len(serialized) <= 6015
    assert serialized.endswith("...[truncated]")
