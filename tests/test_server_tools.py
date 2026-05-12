from __future__ import annotations

import os
import sys
import types
from types import SimpleNamespace

import pytest

sys.path.insert(0, os.path.abspath("src"))


class _FakeFastMCP:
    def __init__(self, name: str) -> None:
        self.name = name

    def tool(self):
        def _decorator(func):
            return func

        return _decorator

    def run(self) -> None:
        return None


sys.modules.setdefault("fastmcp", types.SimpleNamespace(FastMCP=_FakeFastMCP))

from gitlab_mcp import server  # noqa: E402
from gitlab_mcp.gitlab_client import GitLabClientError  # noqa: E402


@pytest.fixture()
def fake_client(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    client = SimpleNamespace()
    monkeypatch.setattr(server, "client", client)
    return client


def test_list_projects_success(fake_client: SimpleNamespace) -> None:
    expected = [{"id": 1, "name": "demo"}]
    fake_client.list_projects = lambda **_: expected

    result = server.list_projects(search="demo", page=1, per_page=20)

    assert result["ok"] is True
    assert result["data"] == expected


def test_list_projects_validation_error() -> None:
    result = server.list_projects(page=0)

    assert result["ok"] is False
    assert result["error"]["type"] == "validation_error"


def test_get_project_success_with_id(fake_client: SimpleNamespace) -> None:
    expected = {"id": 123, "path_with_namespace": "group/repo"}
    fake_client.get_project = lambda project: expected if project == "123" else None

    result = server.get_project(project_id=123)

    assert result["ok"] is True
    assert result["data"]["id"] == 123


def test_get_project_requires_one_identifier() -> None:
    result = server.get_project()

    assert result["ok"] is False
    assert result["error"]["type"] == "validation_error"


def test_list_merge_requests_success(fake_client: SimpleNamespace) -> None:
    expected = [{"iid": 11, "title": "Feature"}]
    fake_client.list_merge_requests = lambda **_: expected

    result = server.list_merge_requests(project="group%2Frepo", state="opened")

    assert result["ok"] is True
    assert result["data"] == expected


def test_get_merge_request_success(fake_client: SimpleNamespace) -> None:
    expected = {"iid": 11, "title": "Feature"}
    fake_client.get_merge_request = lambda **_: expected

    result = server.get_merge_request(project="group%2Frepo", mr_iid=11)

    assert result["ok"] is True
    assert result["data"]["iid"] == 11


def test_get_merge_request_validation_error() -> None:
    result = server.get_merge_request(project="group%2Frepo", mr_iid=0)

    assert result["ok"] is False
    assert result["error"]["type"] == "validation_error"


def test_list_pipelines_success(fake_client: SimpleNamespace) -> None:
    expected = [{"id": 987, "status": "success"}]
    fake_client.list_pipelines = lambda **_: expected

    result = server.list_pipelines(project="group%2Frepo", status="success")

    assert result["ok"] is True
    assert result["data"] == expected


def test_get_pipeline_success(fake_client: SimpleNamespace) -> None:
    expected = {"id": 987, "status": "success"}
    fake_client.get_pipeline = lambda **_: expected

    result = server.get_pipeline(project="group%2Frepo", pipeline_id=987)

    assert result["ok"] is True
    assert result["data"]["id"] == 987


def test_get_pipeline_validation_error() -> None:
    result = server.get_pipeline(project="group%2Frepo", pipeline_id=0)

    assert result["ok"] is False
    assert result["error"]["type"] == "validation_error"


def test_get_job_trace_success(fake_client: SimpleNamespace) -> None:
    expected = "Running with gitlab-runner...\n$ echo hi\nhi\n"
    fake_client.get_job_trace = lambda **_: expected

    result = server.get_job_trace(project="group%2Frepo", job_id=555)

    assert result["ok"] is True
    assert result["data"] == expected


def test_get_job_trace_validation_error() -> None:
    result = server.get_job_trace(project="group%2Frepo", job_id=0)

    assert result["ok"] is False
    assert result["error"]["type"] == "validation_error"


def test_list_commits_success(fake_client: SimpleNamespace) -> None:
    expected = [{"id": "abc1234", "title": "fix: bug"}]
    fake_client.list_commits = lambda **_: expected

    result = server.list_commits(project="group%2Frepo", ref_name="main")

    assert result["ok"] is True
    assert result["data"] == expected


def test_get_commit_success(fake_client: SimpleNamespace) -> None:
    expected = {"id": "abc1234", "title": "fix: bug"}
    fake_client.get_commit = lambda **_: expected

    result = server.get_commit(project="group%2Frepo", sha="abc1234")

    assert result["ok"] is True
    assert result["data"]["id"] == "abc1234"


def test_compare_commits_success(fake_client: SimpleNamespace) -> None:
    expected = {"commits": [{"id": "a1"}, {"id": "b2"}]}
    fake_client.compare_commits = lambda **_: expected

    result = server.compare_commits(project="group%2Frepo", from_ref="v1.2", to_ref="main")

    assert result["ok"] is True
    assert result["data"] == expected


def test_summarize_bugfix_contribution_success(fake_client: SimpleNamespace) -> None:
    fake_client.list_commits = lambda **_: [
        {"id": "c1", "title": "fix: login bug", "message": "fix login", "author_name": "Alice"},
        {"id": "c2", "title": "feat: ui", "message": "feature", "author_name": "Bob"},
    ]
    fake_client.get_commit = lambda **_: {
        "parent_ids": ["p0"],
        "web_url": "https://gitlab.example.com/commit/c1",
    }
    fake_client.compare_commits = lambda **_: {
        "diffs": [{"new_path": "src/auth/login.py"}, {"new_path": "src/auth/session.py"}]
    }

    result = server.summarize_bugfix_contribution(
        project="group%2Frepo",
        since="2026-03-01T00:00:00Z",
        until="2026-03-31T23:59:59Z",
    )

    assert result["ok"] is True
    assert result["data"]["top_contributors"][0]["author"] == "Alice"
    assert result["data"]["top_components"][0]["component"] == "src"


def test_generate_release_notes_success(fake_client: SimpleNamespace) -> None:
    fake_client.list_commits = lambda **_: [
        {
            "id": "a1" * 10,
            "short_id": "a1b2c3d4",
            "title": "feat: add dashboard",
            "message": "feat: add dashboard\n",
            "web_url": "https://gitlab.example.com/commit/1",
        },
        {
            "id": "b2" * 10,
            "short_id": "b2c3d4e5",
            "title": "Merge branch 'feature-x' into main",
            "message": "Merge branch ...",
            "web_url": "https://gitlab.example.com/commit/2",
        },
        {
            "id": "c3" * 10,
            "short_id": "c3d4e5f6",
            "title": "chore: internal cleanup",
            "message": "chore\n",
            "web_url": "https://gitlab.example.com/commit/3",
        },
    ]

    result = server.generate_release_notes(
        project="group%2Frepo",
        since="2026-03-01T00:00:00Z",
        until="2026-03-31T23:59:59Z",
    )

    assert result["ok"] is True
    assert "Release Notes" in result["data"]["release_notes_markdown"]
    assert len(result["data"]["included_commits"]) == 1
    assert result["data"]["included_commits"][0]["title"].startswith("feat:")
    assert len(result["data"]["excluded_commits"]) == 2


def test_list_runners_success(fake_client: SimpleNamespace) -> None:
    expected = [{"id": 1, "description": "r1"}]
    fake_client.list_runners = lambda **_: expected

    result = server.list_runners(page=1, per_page=20)

    assert result["ok"] is True
    assert result["data"] == expected


def test_verify_runner_authentication_success(fake_client: SimpleNamespace) -> None:
    expected = {"id": 99, "token": "glrt-abc"}
    fake_client.verify_runner_authentication = lambda **_: expected

    result = server.verify_runner_authentication(authentication_token="glrt-secret")

    assert result["ok"] is True
    assert result["data"] == expected


def test_tool_maps_gitlab_client_error(fake_client: SimpleNamespace) -> None:
    def _raise_error(**_):
        raise GitLabClientError("boom")

    fake_client.list_projects = _raise_error

    result = server.list_projects()

    assert result["ok"] is False
    assert result["error"]["type"] == "gitlab_api_error"
    assert "boom" in result["error"]["message"]


def test_get_gitlab_connection_info() -> None:
    result = server.get_gitlab_connection_info()
    assert result["ok"] is True
    data = result["data"]
    assert data["gitlab_base_url"]
    assert data["gitlab_api_v4_url"] == f"{data['gitlab_base_url']}/api/v4"
    assert data["auth_mode"] in ("http_basic", "private_token", "none")
    assert data["mcp_transport"]
    assert data["mcp_bind_host"]
    assert isinstance(data["mcp_port"], int)
