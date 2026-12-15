from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    chroma_path: str = "./data/chroma"
    log_level: str = "INFO"
    max_tool_calls: int = Field(default=5, ge=1, le=20)
    max_context_chars: int = Field(default=6000, ge=1000, le=20000)
    approval_required_tools: str = "research"

    # Route selected local capabilities through the MCP server process.
    mcp_enabled: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def tools_requiring_approval(self) -> set[str]:
        return {
            item.strip()
            for item in self.approval_required_tools.split(",")
            if item.strip()
        }

    @property
    def chroma_dir(self) -> Path:
        path = Path(self.chroma_path)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
