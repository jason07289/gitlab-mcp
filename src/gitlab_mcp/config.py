from __future__ import annotations

import os

from pydantic import BaseModel, Field


class Settings(BaseModel):
    gitlab_base_url: str = Field(default="https://gitlab.com")
    gitlab_token: str = Field(default="")
    request_timeout_seconds: float = Field(default=15.0)
    default_per_page: int = Field(default=20)
    max_per_page: int = Field(default=100)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            gitlab_base_url=os.getenv("GITLAB_BASE_URL", "https://gitlab.com"),
            gitlab_token=os.getenv("GITLAB_TOKEN", ""),
            request_timeout_seconds=float(os.getenv("GITLAB_TIMEOUT_SECONDS", "15")),
            default_per_page=int(os.getenv("GITLAB_DEFAULT_PER_PAGE", "20")),
            max_per_page=int(os.getenv("GITLAB_MAX_PER_PAGE", "100")),
        )
