from __future__ import annotations

from contextlib import suppress
from typing import Any

from fastmcp import FastMCP
from pydantic import ValidationError

from gitlab_mcp.config import Settings
from gitlab_mcp.gitlab_client import GitLabClient, GitLabClientError
from gitlab_mcp.schemas import (
    CompareCommitsInput,
    GenerateReleaseNotesInput,
    GetCommitInput,
    GetMergeRequestInput,
    GetPipelineInput,
    GetProjectInput,
    ListCommitsInput,
    ListMergeRequestsInput,
    ListPipelinesInput,
    ListProjectsInput,
    SummarizeBugfixContributionInput,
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
