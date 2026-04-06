from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PaginationInput(BaseModel):
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=20, ge=1, le=100)


class ListProjectsInput(PaginationInput):
    search: str | None = None
    membership: bool | None = None
    owned: bool | None = None


class ProjectRefInput(BaseModel):
    project: str = Field(
        description="GitLab project id or URL-encoded path, e.g. 'group%2Frepo' or '123'"
    )


class GetProjectInput(BaseModel):
    project_id: int | None = None
    project_path: str | None = Field(
        default=None, description="URL-encoded path, e.g. 'group%2Frepo'"
    )


class ListMergeRequestsInput(ProjectRefInput, PaginationInput):
    state: Literal["opened", "closed", "locked", "merged", "all"] | None = None
    source_branch: str | None = None
    target_branch: str | None = None
    labels: str | None = None
    merged_after: str | None = None
    merged_before: str | None = None


class GetMergeRequestInput(ProjectRefInput):
    mr_iid: int = Field(ge=1)


class ListPipelinesInput(ProjectRefInput, PaginationInput):
    ref: str | None = None
    status: str | None = None


class GetPipelineInput(ProjectRefInput):
    pipeline_id: int = Field(ge=1)


class ListCommitsInput(ProjectRefInput, PaginationInput):
    ref_name: str | None = None
    since: str | None = None
    until: str | None = None
    path: str | None = None
    with_stats: bool = False


class GetCommitInput(ProjectRefInput):
    sha: str = Field(min_length=4)
    stats: bool | None = None


class CompareCommitsInput(ProjectRefInput):
    from_ref: str = Field(alias="from", min_length=1)
    to_ref: str = Field(alias="to", min_length=1)
    straight: bool | None = None


class SummarizeBugfixContributionInput(ProjectRefInput):
    since: str = Field(description="ISO-8601 datetime, e.g. 2026-03-01T00:00:00Z")
    until: str = Field(description="ISO-8601 datetime, e.g. 2026-04-01T23:59:59Z")
    branch: str | None = None
    bug_keywords: list[str] = Field(default_factory=lambda: ["fix", "bug", "hotfix", "defect"])
    component_path_rules: dict[str, list[str]] | None = None
    top_n: int = Field(default=5, ge=1, le=20)


class GenerateReleaseNotesInput(ProjectRefInput):
    since: str = Field(description="ISO-8601 start (inclusive), e.g. 2026-03-01T00:00:00Z")
    until: str = Field(description="ISO-8601 end (inclusive), e.g. 2026-03-31T23:59:59Z")
    ref_name: str | None = Field(
        default=None,
        description="Branch or tag to list commits from (default: repository default branch behavior if omitted)",
    )
    categories: list[str] = Field(
        default_factory=lambda: ["Features", "Fixes", "Performance", "Docs", "Others"]
    )
    audience: str = Field(default="customer")
    max_items_per_category: int = Field(default=10, ge=1, le=50)
    max_commits_to_scan: int = Field(default=500, ge=1, le=5000)
    include_merge_commits: bool = Field(
        default=False,
        description="If false, merge commits are listed in excluded_commits only",
    )
