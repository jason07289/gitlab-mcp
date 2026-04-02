from __future__ import annotations

from contextlib import suppress
from typing import Any

from fastmcp import FastMCP
from pydantic import ValidationError

from gitlab_mcp.config import Settings
from gitlab_mcp.gitlab_client import GitLabClient, GitLabClientError
from gitlab_mcp.schemas import (
    GetIssueInput,
    GetMergeRequestInput,
    GetPipelineInput,
    GetProjectInput,
    ListIssuesInput,
    ListMergeRequestsInput,
    ListPipelinesInput,
    ListProjectsInput,
)

mcp = FastMCP(name="gitlab-mcp")
settings = Settings.from_env()
client = GitLabClient(
    base_url=settings.gitlab_base_url,
    token=settings.gitlab_token,
    timeout_seconds=settings.request_timeout_seconds,
)


def _ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


def _error(message: str, *, error_type: str = "tool_error") -> dict[str, Any]:
    return {"ok": False, "error": {"type": error_type, "message": message}}


def _resolve_project(project_id: int | None, project_path: str | None) -> str:
    if project_id is None and not project_path:
        raise ValueError("Either 'project_id' or 'project_path' must be provided.")
    if project_id is not None and project_path:
        raise ValueError("Provide only one of 'project_id' or 'project_path'.")
    return str(project_id) if project_id is not None else str(project_path)


@mcp.tool()
def list_projects(
    search: str | None = None,
    membership: bool | None = None,
    owned: bool | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List projects visible to the token."""
    try:
        params = ListProjectsInput(
            search=search,
            membership=membership,
            owned=owned,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_projects(
                search=params.search,
                membership=params.membership,
                owned=params.owned,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_project(project_id: int | None = None, project_path: str | None = None) -> dict[str, Any]:
    """Get project details by id or URL-encoded path."""
    try:
        params = GetProjectInput(project_id=project_id, project_path=project_path)
        project = _resolve_project(params.project_id, params.project_path)
        return _ok(client.get_project(project))
    except (ValidationError, ValueError) as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_issues(
    project: str,
    state: str | None = None,
    assignee: str | None = None,
    labels: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List issues for a project."""
    try:
        params = ListIssuesInput(
            project=project,
            state=state,
            assignee=assignee,
            labels=labels,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_issues(
                project=params.project,
                state=params.state,
                assignee=params.assignee,
                labels=params.labels,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_issue(project: str, issue_iid: int) -> dict[str, Any]:
    """Get issue details from a project."""
    try:
        params = GetIssueInput(project=project, issue_iid=issue_iid)
        return _ok(client.get_issue(project=params.project, issue_iid=params.issue_iid))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_merge_requests(
    project: str,
    state: str | None = None,
    source_branch: str | None = None,
    target_branch: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List merge requests for a project."""
    try:
        params = ListMergeRequestsInput(
            project=project,
            state=state,
            source_branch=source_branch,
            target_branch=target_branch,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_merge_requests(
                project=params.project,
                state=params.state,
                source_branch=params.source_branch,
                target_branch=params.target_branch,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_merge_request(project: str, mr_iid: int) -> dict[str, Any]:
    """Get merge request details from a project."""
    try:
        params = GetMergeRequestInput(project=project, mr_iid=mr_iid)
        return _ok(client.get_merge_request(project=params.project, mr_iid=params.mr_iid))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_pipelines(
    project: str,
    ref: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List pipelines for a project."""
    try:
        params = ListPipelinesInput(
            project=project,
            ref=ref,
            status=status,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_pipelines(
                project=params.project,
                ref=params.ref,
                status=params.status,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_pipeline(project: str, pipeline_id: int) -> dict[str, Any]:
    """Get pipeline details from a project."""
    try:
        params = GetPipelineInput(project=project, pipeline_id=pipeline_id)
        return _ok(client.get_pipeline(project=params.project, pipeline_id=params.pipeline_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


def run() -> None:
    mcp.run()


with suppress(Exception):
    import atexit

    atexit.register(client.close)
