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
        token: str = "",
        username: str = "",
        password: str = "",
        timeout_seconds: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        user = (username or "").strip()
        pwd = password or ""
        has_basic = bool(user) and bool(pwd)
        incomplete_basic = (bool(user) or bool(pwd)) and not has_basic
        if incomplete_basic and not token:
            raise GitLabClientError(
                "Set both GITLAB_USERNAME and GITLAB_PASSWORD for HTTP Basic auth, "
                "or set GITLAB_TOKEN for PRIVATE-TOKEN auth."
            )
        headers = {"Accept": "application/json"}
        auth: tuple[str, str] | None = None
        if has_basic:
            auth = (user, pwd)
        elif token:
            headers["PRIVATE-TOKEN"] = token
        self._client = httpx.Client(
            base_url=f"{self.base_url}/api/v4",
            headers=headers,
            auth=auth,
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

    def list_merge_requests(
        self,
        *,
        project: str,
        state: str | None,
        source_branch: str | None,
        target_branch: str | None,
        labels: str | None,
        merged_after: str | None,
        merged_before: str | None,
        page: int,
        per_page: int,
    ) -> Any:
        params = {
            "state": state,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "labels": labels,
            "merged_after": merged_after,
            "merged_before": merged_before,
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

    def list_commits(
        self,
        *,
        project: str,
        ref_name: str | None,
        since: str | None,
        until: str | None,
        path: str | None,
        with_stats: bool,
        page: int,
        per_page: int,
    ) -> Any:
        params = {
            "ref_name": ref_name,
            "since": since,
            "until": until,
            "path": path,
            "with_stats": with_stats,
            "page": page,
            "per_page": per_page,
        }
        return self._request("GET", f"/projects/{project}/repository/commits", _clean_params(params))

    def get_commit(self, *, project: str, sha: str, stats: bool | None = None) -> Any:
        return self._request(
            "GET",
            f"/projects/{project}/repository/commits/{sha}",
            _clean_params({"stats": stats}),
        )

    def compare_commits(
        self,
        *,
        project: str,
        from_ref: str,
        to_ref: str,
        straight: bool | None = None,
    ) -> Any:
        return self._request(
            "GET",
            f"/projects/{project}/repository/compare",
            _clean_params({"from": from_ref, "to": to_ref, "straight": straight}),
        )

    def list_tags(self, *, project: str, page: int = 1, per_page: int = 100) -> Any:
        return self._request(
            "GET",
            f"/projects/{project}/repository/tags",
            _clean_params({"page": page, "per_page": per_page}),
        )

    def list_merge_request_commits(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{project}/merge_requests/{mr_iid}/commits")

    def get_merge_request_changes(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{project}/merge_requests/{mr_iid}/changes")


def _clean_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}
