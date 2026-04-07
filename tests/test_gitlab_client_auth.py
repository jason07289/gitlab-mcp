from __future__ import annotations

import os
import sys
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.abspath("src"))

from gitlab_mcp.gitlab_client import GitLabClient, GitLabClientError  # noqa: E402


def test_uses_private_token_when_no_basic() -> None:
    with patch("gitlab_mcp.gitlab_client.httpx.Client") as mock_client:
        GitLabClient(base_url="https://gitlab.com", token="secret")
        kwargs = mock_client.call_args_list[0].kwargs
        assert kwargs["headers"].get("PRIVATE-TOKEN") == "secret"
        assert kwargs["auth"] is None


def test_uses_http_basic_when_username_and_password_set() -> None:
    with patch("gitlab_mcp.gitlab_client.httpx.Client") as mock_client:
        GitLabClient(base_url="https://gitlab.com", username="alice", password="secret")
        kwargs = mock_client.call_args_list[0].kwargs
        assert kwargs["auth"] == ("alice", "secret")
        assert "PRIVATE-TOKEN" not in kwargs["headers"]


def test_basic_takes_precedence_over_token() -> None:
    with patch("gitlab_mcp.gitlab_client.httpx.Client") as mock_client:
        GitLabClient(
            base_url="https://gitlab.com",
            token="pat-only",
            username="alice",
            password="secret",
        )
        kwargs = mock_client.call_args_list[0].kwargs
        assert kwargs["auth"] == ("alice", "secret")
        assert "PRIVATE-TOKEN" not in kwargs["headers"]


def test_incomplete_basic_without_token_raises() -> None:
    with pytest.raises(GitLabClientError, match="GITLAB_TOKEN"):
        GitLabClient(base_url="https://gitlab.com", username="only-user")


def test_incomplete_basic_with_token_falls_back_to_token() -> None:
    with patch("gitlab_mcp.gitlab_client.httpx.Client") as mock_client:
        GitLabClient(base_url="https://gitlab.com", token="pat", username="orphan-user")
        kwargs = mock_client.call_args_list[0].kwargs
        assert kwargs["headers"].get("PRIVATE-TOKEN") == "pat"
        assert kwargs["auth"] is None


def test_no_auth_when_all_empty() -> None:
    with patch("gitlab_mcp.gitlab_client.httpx.Client") as mock_client:
        GitLabClient(base_url="https://gitlab.com")
        kwargs = mock_client.call_args_list[0].kwargs
        assert kwargs["auth"] is None
        assert "PRIVATE-TOKEN" not in kwargs["headers"]
