from __future__ import annotations

from contextlib import suppress
from typing import Any, Literal
from urllib.parse import urlparse

from fastmcp import FastMCP
from pydantic import ValidationError

from gitlab_mcp.config import Settings
from gitlab_mcp.gitlab_client import GitLabClient, GitLabClientError
from gitlab_mcp.schemas import (
    AssignRunnerToProjectInput,
    CompareCommitsInput,
    CreateRunnerWithRegistrationTokenInput,
    GenerateReleaseNotesInput,
    GetCommitInput,
    GetJobTraceInput,
    GetMergeRequestInput,
    GetPipelineInput,
    GetProjectInput,
    GetRunnerInput,
    ListCommitsInput,
    ListGroupRunnersInput,
    ListMergeRequestsInput,
    ListPipelinesInput,
    ListProjectRunnersInput,
    ListProjectsInput,
    ListRunnerJobsInput,
    ListRunnersInput,
    ResetGroupRunnerRegistrationTokenInput,
    RunnerAuthenticationTokenInput,
    SummarizeBugfixContributionInput,
    UnassignRunnerFromProjectInput,
    UpdateRunnerInput,
    VerifyRunnerInput,
)

mcp = FastMCP(name="gitlab-mcp")
settings = Settings.from_env()
client = GitLabClient(
    base_url=settings.gitlab_base_url,
    token=settings.gitlab_token,
    username=settings.gitlab_username,
    password=settings.gitlab_password,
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


def _gitlab_connection_info_payload() -> dict[str, Any]:
    """Non-secret snapshot of GitLab + MCP bind settings (from process env)."""
    base = settings.gitlab_base_url.rstrip("/")
    parsed = urlparse(settings.gitlab_base_url)
    path_prefix = (parsed.path or "").rstrip("/")
    has_basic = bool((settings.gitlab_username or "").strip()) and bool(settings.gitlab_password or "")
    if has_basic:
        auth_mode: Literal["http_basic", "private_token", "none"] = "http_basic"
    elif (settings.gitlab_token or "").strip():
        auth_mode = "private_token"
    else:
        auth_mode = "none"
    return {
        "gitlab_base_url": base,
        "gitlab_scheme": parsed.scheme if parsed.scheme else None,
        "gitlab_host": parsed.hostname,
        "gitlab_netloc": parsed.netloc or None,
        "gitlab_path_prefix": path_prefix if path_prefix else None,
        "gitlab_api_v4_url": f"{base}/api/v4",
        "auth_mode": auth_mode,
        "mcp_transport": settings.mcp_transport,
        "mcp_bind_host": settings.mcp_host,
        "mcp_port": settings.mcp_port,
    }


@mcp.tool()
def get_gitlab_connection_info() -> dict[str, Any]:
    """Report which GitLab host/base URL this MCP is configured to use (from env), plus API v4 URL, auth mode, and MCP server bind settings. Does not expose tokens or passwords."""
    return _ok(_gitlab_connection_info_payload())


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
    """Get project details by id, path_with_namespace, or project web URL (same host as GITLAB_BASE_URL)."""
    try:
        params = GetProjectInput(project_id=project_id, project_path=project_path)
        project = _resolve_project(params.project_id, params.project_path)
        return _ok(client.get_project(project))
    except (ValidationError, ValueError) as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_merge_requests(
    project: str,
    state: str | None = None,
    source_branch: str | None = None,
    target_branch: str | None = None,
    labels: str | None = None,
    merged_after: str | None = None,
    merged_before: str | None = None,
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
            labels=labels,
            merged_after=merged_after,
            merged_before=merged_before,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_merge_requests(
                project=params.project,
                state=params.state,
                source_branch=params.source_branch,
                target_branch=params.target_branch,
                labels=params.labels,
                merged_after=params.merged_after,
                merged_before=params.merged_before,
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


@mcp.tool()
def get_job_trace(project: str, job_id: int) -> dict[str, Any]:
    """Get plain-text CI job log (trace) for a project job (GET /projects/:id/jobs/:job_id/trace)."""
    try:
        params = GetJobTraceInput(project=project, job_id=job_id)
        return _ok(client.get_job_trace(project=params.project, job_id=params.job_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_commits(
    project: str,
    ref_name: str | None = None,
    since: str | None = None,
    until: str | None = None,
    path: str | None = None,
    with_stats: bool = False,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List commits for a project."""
    try:
        params = ListCommitsInput(
            project=project,
            ref_name=ref_name,
            since=since,
            until=until,
            path=path,
            with_stats=with_stats,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_commits(
                project=params.project,
                ref_name=params.ref_name,
                since=params.since,
                until=params.until,
                path=params.path,
                with_stats=params.with_stats,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_commit(project: str, sha: str, stats: bool | None = None) -> dict[str, Any]:
    """Get commit details from a project."""
    try:
        params = GetCommitInput(project=project, sha=sha, stats=stats)
        return _ok(client.get_commit(project=params.project, sha=params.sha, stats=params.stats))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def compare_commits(
    project: str,
    from_ref: str,
    to_ref: str,
    straight: bool | None = None,
) -> dict[str, Any]:
    """Compare two refs (branch/tag/sha) in a project."""
    try:
        params = CompareCommitsInput(project=project, **{"from": from_ref, "to": to_ref, "straight": straight})
        return _ok(
            client.compare_commits(
                project=params.project,
                from_ref=params.from_ref,
                to_ref=params.to_ref,
                straight=params.straight,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_runners(
    scope: str | None = None,
    runner_type: str | None = None,
    status: str | None = None,
    paused: bool | None = None,
    tag_list: str | list[str] | None = None,
    version_prefix: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List runners available to the current user (GET /runners)."""
    try:
        params = ListRunnersInput(
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_runners(
                scope=params.scope,
                runner_type=params.runner_type,
                status=params.status,
                paused=params.paused,
                tag_list=params.tag_list,
                version_prefix=params.version_prefix,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_all_runners(
    scope: str | None = None,
    runner_type: str | None = None,
    status: str | None = None,
    paused: bool | None = None,
    tag_list: str | list[str] | None = None,
    version_prefix: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List all runners on the instance (GET /runners/all). Requires admin or auditor."""
    try:
        params = ListRunnersInput(
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_all_runners(
                scope=params.scope,
                runner_type=params.runner_type,
                status=params.status,
                paused=params.paused,
                tag_list=params.tag_list,
                version_prefix=params.version_prefix,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_runner(runner_id: int) -> dict[str, Any]:
    """Get details for a runner by ID (GET /runners/:id)."""
    try:
        params = GetRunnerInput(runner_id=runner_id)
        return _ok(client.get_runner(runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def update_runner(
    runner_id: int,
    description: str | None = None,
    paused: bool | None = None,
    active: bool | None = None,
    tag_list: str | list[str] | None = None,
    run_untagged: bool | None = None,
    locked: bool | None = None,
    access_level: str | None = None,
    maximum_timeout: int | None = None,
    maintenance_note: str | None = None,
) -> dict[str, Any]:
    """Update runner settings (PUT /runners/:id). Prefer paused over active."""
    try:
        params = UpdateRunnerInput(
            runner_id=runner_id,
            description=description,
            paused=paused,
            active=active,
            tag_list=tag_list,
            run_untagged=run_untagged,
            locked=locked,
            access_level=access_level,
            maximum_timeout=maximum_timeout,
            maintenance_note=maintenance_note,
        )
        return _ok(
            client.update_runner(
                runner_id=params.runner_id,
                description=params.description,
                paused=params.paused,
                active=params.active,
                tag_list=params.tag_list,
                run_untagged=params.run_untagged,
                locked=params.locked,
                access_level=params.access_level,
                maximum_timeout=params.maximum_timeout,
                maintenance_note=params.maintenance_note,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def delete_runner(runner_id: int) -> dict[str, Any]:
    """Delete a runner by ID (DELETE /runners/:id)."""
    try:
        params = GetRunnerInput(runner_id=runner_id)
        return _ok(client.delete_runner(runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_runner_jobs(
    runner_id: int,
    system_id: str | None = None,
    status: str | None = None,
    order_by: str | None = None,
    sort: Literal["asc", "desc"] | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List jobs processed by a runner (GET /runners/:id/jobs)."""
    try:
        params = ListRunnerJobsInput(
            runner_id=runner_id,
            system_id=system_id,
            status=status,
            order_by=order_by,
            sort=sort,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_runner_jobs(
                runner_id=params.runner_id,
                system_id=params.system_id,
                status=params.status,
                order_by=params.order_by,
                sort=params.sort,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_runner_managers(runner_id: int) -> dict[str, Any]:
    """List runner managers (version, platform, system_id) for a runner (GET /runners/:id/managers)."""
    try:
        params = GetRunnerInput(runner_id=runner_id)
        return _ok(client.list_runner_managers(runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_project_runners(
    project: str,
    scope: str | None = None,
    runner_type: str | None = None,
    status: str | None = None,
    paused: bool | None = None,
    tag_list: str | list[str] | None = None,
    version_prefix: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List runners available to a project (GET /projects/:id/runners)."""
    try:
        params = ListProjectRunnersInput(
            project=project,
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_project_runners(
                project=params.project,
                scope=params.scope,
                runner_type=params.runner_type,
                status=params.status,
                paused=params.paused,
                tag_list=params.tag_list,
                version_prefix=params.version_prefix,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def assign_runner_to_project(project: str, runner_id: int) -> dict[str, Any]:
    """Assign a project runner to a project (POST /projects/:id/runners)."""
    try:
        params = AssignRunnerToProjectInput(project=project, runner_id=runner_id)
        return _ok(client.assign_runner_to_project(project=params.project, runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def unassign_runner_from_project(project: str, runner_id: int) -> dict[str, Any]:
    """Unassign a runner from a project (DELETE /projects/:id/runners/:runner_id)."""
    try:
        params = UnassignRunnerFromProjectInput(project=project, runner_id=runner_id)
        return _ok(client.unassign_runner_from_project(project=params.project, runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def list_group_runners(
    group_id: int,
    runner_type: str | None = None,
    status: str | None = None,
    paused: bool | None = None,
    tag_list: str | list[str] | None = None,
    version_prefix: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> dict[str, Any]:
    """List runners for a group (GET /groups/:id/runners)."""
    try:
        params = ListGroupRunnersInput(
            group_id=group_id,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return _ok(
            client.list_group_runners(
                group_id=params.group_id,
                runner_type=params.runner_type,
                status=params.status,
                paused=params.paused,
                tag_list=params.tag_list,
                version_prefix=params.version_prefix,
                page=params.page,
                per_page=params.per_page,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def create_runner_with_registration_token(
    registration_token: str,
    description: str | None = None,
    paused: bool | None = None,
    active: bool | None = None,
    locked: bool | None = None,
    run_untagged: bool | None = None,
    tag_list: str | list[str] | None = None,
    access_level: str | None = None,
    maximum_timeout: int | None = None,
    maintenance_note: str | None = None,
    maintainer_note: str | None = None,
) -> dict[str, Any]:
    """Register a runner with a registration token (POST /runners). May return 410 if legacy registration is disabled."""
    try:
        params = CreateRunnerWithRegistrationTokenInput(
            registration_token=registration_token,
            description=description,
            paused=paused,
            active=active,
            locked=locked,
            run_untagged=run_untagged,
            tag_list=tag_list,
            access_level=access_level,
            maximum_timeout=maximum_timeout,
            maintenance_note=maintenance_note,
            maintainer_note=maintainer_note,
        )
        return _ok(
            client.create_runner_with_registration_token(
                registration_token=params.registration_token,
                description=params.description,
                paused=params.paused,
                active=params.active,
                locked=params.locked,
                run_untagged=params.run_untagged,
                tag_list=params.tag_list,
                access_level=params.access_level,
                maximum_timeout=params.maximum_timeout,
                maintenance_note=params.maintenance_note,
                maintainer_note=params.maintainer_note,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def delete_runner_by_authentication_token(authentication_token: str) -> dict[str, Any]:
    """Delete a runner using its authentication token (DELETE /runners with token). Does not use PRIVATE-TOKEN."""
    try:
        params = RunnerAuthenticationTokenInput(authentication_token=authentication_token)
        return _ok(client.delete_runner_by_authentication_token(authentication_token=params.authentication_token))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def verify_runner_authentication(
    authentication_token: str,
    system_id: str | None = None,
) -> dict[str, Any]:
    """Verify runner credentials (POST /runners/verify). Uses the runner token only, not PRIVATE-TOKEN."""
    try:
        params = VerifyRunnerInput(authentication_token=authentication_token, system_id=system_id)
        return _ok(
            client.verify_runner_authentication(
                authentication_token=params.authentication_token,
                system_id=params.system_id,
            )
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def reset_instance_runner_registration_token() -> dict[str, Any]:
    """Reset the instance runner registration token (admin)."""
    try:
        return _ok(client.reset_instance_runner_registration_token())
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def reset_project_runner_registration_token(project: str) -> dict[str, Any]:
    """Reset a project's runner registration token."""
    try:
        return _ok(client.reset_project_runner_registration_token(project=project))
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def reset_group_runner_registration_token(group_id: int) -> dict[str, Any]:
    """Reset a group's runner registration token."""
    try:
        params = ResetGroupRunnerRegistrationTokenInput(group_id=group_id)
        return _ok(client.reset_group_runner_registration_token(group_id=params.group_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def reset_runner_authentication_token_by_runner_id(runner_id: int) -> dict[str, Any]:
    """Reset a runner authentication token using the runner ID and PRIVATE-TOKEN (POST /runners/:id/reset_authentication_token)."""
    try:
        params = GetRunnerInput(runner_id=runner_id)
        return _ok(client.reset_runner_authentication_token_by_runner_id(runner_id=params.runner_id))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def reset_runner_authentication_token_by_current_token(authentication_token: str) -> dict[str, Any]:
    """Reset a runner authentication token using the current token (POST /runners/reset_authentication_token)."""
    try:
        params = RunnerAuthenticationTokenInput(authentication_token=authentication_token)
        return _ok(
            client.reset_runner_authentication_token_by_current_token(authentication_token=params.authentication_token)
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def get_runner_job_router_discovery(authentication_token: str) -> dict[str, Any]:
    """Job Router discovery (GET /runners/router/discovery) using Runner-Token header."""
    try:
        params = RunnerAuthenticationTokenInput(authentication_token=authentication_token)
        return _ok(client.get_runner_job_router_discovery(authentication_token=params.authentication_token))
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def summarize_bugfix_contribution(
    project: str,
    since: str,
    until: str,
    branch: str | None = None,
    bug_keywords: list[str] | None = None,
    component_path_rules: dict[str, list[str]] | None = None,
    top_n: int = 5,
) -> dict[str, Any]:
    """Summarize bugfix contributors and most changed components."""
    try:
        params = SummarizeBugfixContributionInput(
            project=project,
            since=since,
            until=until,
            branch=branch,
            bug_keywords=bug_keywords or ["fix", "bug", "hotfix", "defect"],
            component_path_rules=component_path_rules,
            top_n=top_n,
        )
        commits = client.list_commits(
            project=params.project,
            ref_name=params.branch,
            since=params.since,
            until=params.until,
            path=None,
            with_stats=False,
            page=1,
            per_page=100,
        )

        keywords = [k.lower() for k in params.bug_keywords]
        contributor_counts: dict[str, int] = {}
        component_counts: dict[str, int] = {}
        evidence_samples: list[dict[str, str]] = []

        for commit in commits:
            title = (commit.get("title") or "").lower()
            message = (commit.get("message") or "").lower()
            if not any(keyword in title or keyword in message for keyword in keywords):
                continue

            author = commit.get("author_name") or "unknown"
            contributor_counts[author] = contributor_counts.get(author, 0) + 1

            sha = commit.get("id")
            if sha:
                detail = client.get_commit(project=params.project, sha=sha, stats=True)
                parent_ids = detail.get("parent_ids") or []
                if parent_ids:
                    compare = client.compare_commits(
                        project=params.project,
                        from_ref=parent_ids[0],
                        to_ref=sha,
                        straight=True,
                    )
                    for diff_item in compare.get("diffs", []):
                        diff_path = diff_item.get("new_path") or diff_item.get("old_path") or ""
                        component = _map_component(diff_path, params.component_path_rules)
                        component_counts[component] = component_counts.get(component, 0) + 1
                else:
                    component_counts["unknown"] = component_counts.get("unknown", 0) + 1
                if len(evidence_samples) < 10:
                    evidence_samples.append(
                        {
                            "sha": sha,
                            "title": commit.get("title") or "",
                            "web_url": detail.get("web_url") or "",
                        }
                    )

        top_contributors = sorted(
            [{"author": name, "bugfix_count": count} for name, count in contributor_counts.items()],
            key=lambda item: item["bugfix_count"],
            reverse=True,
        )[: params.top_n]
        top_components = sorted(
            [{"component": name, "change_count": count} for name, count in component_counts.items()],
            key=lambda item: item["change_count"],
            reverse=True,
        )[: params.top_n]

        return _ok(
            {
                "period": {"since": params.since, "until": params.until, "branch": params.branch},
                "top_contributors": top_contributors,
                "top_components": top_components,
                "evidence_samples": evidence_samples,
                "total_scanned_commits": len(commits),
            }
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


@mcp.tool()
def generate_release_notes(
    project: str,
    since: str,
    until: str,
    ref_name: str | None = None,
    categories: list[str] | None = None,
    audience: str = "customer",
    max_items_per_category: int = 10,
    max_commits_to_scan: int = 500,
    include_merge_commits: bool = False,
) -> dict[str, Any]:
    """Generate customer-facing release notes from commits in a time range."""
    try:
        params = GenerateReleaseNotesInput(
            project=project,
            since=since,
            until=until,
            ref_name=ref_name,
            categories=categories or ["Features", "Fixes", "Performance", "Docs", "Others"],
            audience=audience,
            max_items_per_category=max_items_per_category,
            max_commits_to_scan=max_commits_to_scan,
            include_merge_commits=include_merge_commits,
        )

        commits = _paginate_list_commits(
            client,
            project=params.project,
            ref_name=params.ref_name,
            since=params.since,
            until=params.until,
            max_commits=params.max_commits_to_scan,
        )

        buckets: dict[str, list[dict[str, Any]]] = {category: [] for category in params.categories}
        excluded_commits: list[dict[str, Any]] = []
        included_commits: list[dict[str, Any]] = []

        for commit in commits:
            title = (commit.get("title") or "").strip() or _first_line(commit.get("message") or "")
            sha = commit.get("id") or commit.get("short_id") or ""
            web_url = commit.get("web_url") or ""
            message = commit.get("message") or ""

            if _is_merge_commit_title(title):
                if not params.include_merge_commits:
                    excluded_commits.append({"sha": sha, "title": title, "reason": "merge_commit"})
                    continue

            if _is_internal_only(title, []):
                excluded_commits.append({"sha": sha, "title": title, "reason": "internal_or_chore"})
                continue

            category = _categorize_commit(title, message, params.categories)
            if len(buckets[category]) >= params.max_items_per_category:
                excluded_commits.append({"sha": sha, "title": title, "reason": "category_limit"})
                continue

            item = {
                "sha": sha,
                "short_id": commit.get("short_id") or (sha[:8] if sha else ""),
                "title": title,
                "web_url": web_url,
                "category": category,
            }
            buckets[category].append(item)
            included_commits.append(item)

        period_label = f"{params.since} — {params.until}"
        ref_label = params.ref_name or "default branch"
        markdown_lines = [
            f"# Release Notes ({period_label}, {ref_label})",
            "",
            f"Audience: {params.audience}",
            "",
        ]
        for category in params.categories:
            markdown_lines.append(f"## {category}")
            if not buckets[category]:
                markdown_lines.append("- No notable changes in this category.")
            else:
                for item in buckets[category]:
                    suffix = f" [`{item['short_id']}`]({item['web_url']})" if item["web_url"] else f" (`{item['short_id']}`)"
                    markdown_lines.append(f"- {item['title']}{suffix}")
            markdown_lines.append("")

        return _ok(
            {
                "release_notes_markdown": "\n".join(markdown_lines).strip(),
                "included_commits": included_commits,
                "excluded_commits": excluded_commits,
                "meta": {
                    "since": params.since,
                    "until": params.until,
                    "ref_name": params.ref_name,
                    "total_commits_scanned": len(commits),
                    "include_merge_commits": params.include_merge_commits,
                },
            }
        )
    except ValidationError as exc:
        return _error(str(exc), error_type="validation_error")
    except GitLabClientError as exc:
        return _error(str(exc), error_type="gitlab_api_error")


def _paginate_list_commits(
    gitlab_client: GitLabClient,
    *,
    project: str,
    ref_name: str | None,
    since: str,
    until: str,
    max_commits: int,
) -> list[dict[str, Any]]:
    commits: list[dict[str, Any]] = []
    page = 1
    while len(commits) < max_commits:
        per_page = min(100, max_commits - len(commits))
        batch = gitlab_client.list_commits(
            project=project,
            ref_name=ref_name,
            since=since,
            until=until,
            path=None,
            with_stats=False,
            page=page,
            per_page=per_page,
        )
        if not batch:
            break
        commits.extend(batch)
        if len(batch) < per_page:
            break
        page += 1
    return commits[:max_commits]


def _first_line(text: str) -> str:
    return text.split("\n", 1)[0].strip()


def _is_merge_commit_title(title: str) -> bool:
    t = title.lower()
    return t.startswith("merge branch") or t.startswith("merge pull request") or t.startswith("merge remote-tracking")


def _categorize_commit(title: str, message: str, categories: list[str]) -> str:
    title_l = title.lower()
    message_l = (message or "").lower()
    combined = f"{title_l}\n{message_l}"
    rules: list[tuple[str, tuple[str, ...]]] = [
        ("Fixes", ("fix", "bug", "hotfix", "defect")),
        ("Performance", ("perf", "performance", "optimi")),
        ("Docs", ("doc", "documentation", "readme")),
        ("Features", ("feat", "feature", "add", "introduce")),
    ]
    for category, tokens in rules:
        if category not in categories:
            continue
        if any(token in title_l for token in tokens) or any(token in combined for token in tokens):
            return category
    return "Others" if "Others" in categories else categories[0]


def _map_component(path: str, rules: dict[str, list[str]] | None) -> str:
    if not path:
        return "unknown"
    if rules:
        for component, prefixes in rules.items():
            if any(path.startswith(prefix) for prefix in prefixes):
                return component
    return path.split("/", 1)[0] if "/" in path else path


def _is_internal_only(title: str, labels: list[str]) -> bool:
    title_l = title.lower()
    labels_l = [label.lower() for label in labels]
    internal_markers = ("chore", "internal", "refactor", "ci")
    return any(marker in title_l for marker in internal_markers) or any(
        marker in label for marker in internal_markers for label in labels_l
    )


def run() -> None:
    transport = settings.mcp_transport
    if transport == "http":
        mcp.run(transport="http", host=settings.mcp_host, port=settings.mcp_port)
    elif transport == "sse":
        mcp.run(transport="sse", host=settings.mcp_host, port=settings.mcp_port)
    else:
        mcp.run()


with suppress(Exception):
    import atexit

    atexit.register(client.close)
