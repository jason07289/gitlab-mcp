from __future__ import annotations

import os

from pydantic import BaseModel, Field


class Settings(BaseModel):
    gitlab_base_url: str = Field(default="https://gitlab.com")
    gitlab_token: str = Field(default="")
    gitlab_username: str = Field(default="")
    gitlab_password: str = Field(default="")
    request_timeout_seconds: float = Field(default=15.0)
    default_per_page: int = Field(default=20)
    max_per_page: int = Field(default=100)
    mcp_transport: str = Field(default="stdio")
    mcp_host: str = Field(default="127.0.0.1")
    mcp_port: int = Field(default=8000)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            gitlab_base_url=os.getenv("GITLAB_BASE_URL", "https://gitlab.com"),
            gitlab_token=os.getenv("GITLAB_TOKEN", ""),
            gitlab_username=os.getenv("GITLAB_USERNAME", ""),
            gitlab_password=os.getenv("GITLAB_PASSWORD", ""),
            request_timeout_seconds=float(os.getenv("GITLAB_TIMEOUT_SECONDS", "15")),
            default_per_page=int(os.getenv("GITLAB_DEFAULT_PER_PAGE", "20")),
            max_per_page=int(os.getenv("GITLAB_MAX_PER_PAGE", "100")),
            mcp_transport=os.getenv("MCP_TRANSPORT", "stdio").strip().lower(),
            mcp_host=os.getenv("MCP_HOST", "127.0.0.1"),
            mcp_port=int(os.getenv("MCP_PORT", "8000")),
        )
