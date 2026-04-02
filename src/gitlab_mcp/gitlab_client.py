from __future__ import annotations

from typing import Any

import httpx


class GitLabClientError(RuntimeError):
    """Raised when GitLab API calls fail."""


class GitLabClient:
    def __init__(
        self,
        *,
        base_url: str,
        token: str,
        timeout_seconds: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        headers = {"Accept": "application/json"}
        if token:
            headers["PRIVATE-TOKEN"] = token
        self._client = httpx.Client(
            base_url=f"{self.base_url}/api/v4",
            headers=headers,
            timeout=self.timeout_seconds,
        )

    def close(self) -> None:
        self._client.close()

    def _request(self, method: str, path: str, params: dict[str, Any] | None = None) -> Any:
        response = self._client.request(method, path, params=params)
        if response.status_code >= 400:
            message = f"GitLab API error {response.status_code} for {path}: {response.text}"
            raise GitLabClientError(message)
        return response.json()

    def list_projects(self, *, search: str | None, membership: bool | None, owned: bool | None, page: int, per_page: int) -> Any:
        params = {
            "search": search,
            "membership": membership,
            "owned": owned,
            "page": page,
            "per_page": per_page,
        }
        return self._request("GET", "/projects", _clean_params(params))

    def get_project(self, project: str) -> Any:
        return self._request("GET", f"/projects/{project}")

    def list_issues(
        self,
        *,
        project: str,
        state: str | None,
        assignee: str | None,
        labels: str | None,
        page: int,
        per_page: int,
    ) -> Any:
        params = {
            "state": state,
            "assignee_username": assignee,
            "labels": labels,
            "page": page,
            "per_page": per_page,
        }
        return self._request("GET", f"/projects/{project}/issues", _clean_params(params))

    def get_issue(self, *, project: str, issue_iid: int) -> Any:
        return self._request("GET", f"/projects/{project}/issues/{issue_iid}")

    def list_merge_requests(
        self,
        *,
        project: str,
        state: str | None,
        source_branch: str | None,
        target_branch: str | None,
        page: int,
        per_page: int,
    ) -> Any:
        params = {
            "state": state,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "page": page,
            "per_page": per_page,
        }
        return self._request(
            "GET",
            f"/projects/{project}/merge_requests",
            _clean_params(params),
        )

    def get_merge_request(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{project}/merge_requests/{mr_iid}")

    def list_pipelines(
        self,
        *,
        project: str,
        ref: str | None,
        status: str | None,
        page: int,
        per_page: int,
    ) -> Any:
        params = {
            "ref": ref,
            "status": status,
            "page": page,
            "per_page": per_page,
        }
        return self._request("GET", f"/projects/{project}/pipelines", _clean_params(params))

    def get_pipeline(self, *, project: str, pipeline_id: int) -> Any:
        return self._request("GET", f"/projects/{project}/pipelines/{pipeline_id}")


def _clean_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}
