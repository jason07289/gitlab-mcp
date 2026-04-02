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


class ListIssuesInput(ProjectRefInput, PaginationInput):
    state: Literal["opened", "closed", "all"] | None = None
    assignee: str | None = None
    labels: str | None = None


class GetIssueInput(ProjectRefInput):
    issue_iid: int = Field(ge=1)


class ListMergeRequestsInput(ProjectRefInput, PaginationInput):
    state: Literal["opened", "closed", "locked", "merged", "all"] | None = None
    source_branch: str | None = None
    target_branch: str | None = None


class GetMergeRequestInput(ProjectRefInput):
    mr_iid: int = Field(ge=1)


class ListPipelinesInput(ProjectRefInput, PaginationInput):
    ref: str | None = None
    status: str | None = None


class GetPipelineInput(ProjectRefInput):
    pipeline_id: int = Field(ge=1)
