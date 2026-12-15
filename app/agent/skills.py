"""Load reviewed, repository-local skill instructions for agent workflows."""
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2] / "skills"


def load_skill(name: str = "enterprise-operations", max_chars: int = 5000) -> str:
    """Load a known skill file; reject path traversal and cap prompt size."""
    if not name.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Invalid skill name.")
    path = SKILL_ROOT / name / "SKILL.md"
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")[:max_chars]
