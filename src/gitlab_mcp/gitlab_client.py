from __future__ import annotations

from typing import Any
from urllib.parse import quote, unquote, urlparse

import httpx


class GitLabClientError(RuntimeError):
    """Raised when GitLab API calls fail."""


def _gitlab_project_ref(project: str) -> str:
    """Normalize project for /projects/:id path segment (numeric id or URL-encoded path)."""
    p = (project or "").strip()
    if not p:
        return p
    if p.isdigit():
        return p
    if "%2f" in p.lower():
        return p
    if "/" in p:
        return quote(p, safe="")
    return p


def _project_path_from_gitlab_web_url(web_url: str, gitlab_base_url: str) -> str | None:
    """If web_url is a project page under gitlab_base_url, return path_with_namespace (slashes)."""
    w = web_url.strip()
    if not w.lower().startswith(("http://", "https://")):
        return None
    pu, pb = urlparse(w), urlparse(gitlab_base_url.strip().rstrip("/"))
    if not pu.netloc or not pb.netloc:
        return None
    if pu.netloc.lower() != pb.netloc.lower():
        return None
    base_path = (pb.path or "").rstrip("/")
    full_path = (pu.path or "").rstrip("/")
    if base_path:
        if full_path == base_path:
            return None
        if not full_path.startswith(base_path + "/"):
            return None
        rel = full_path[len(base_path) :].lstrip("/")
    else:
        rel = full_path.lstrip("/")
    if not rel:
        return None
    if "/-/" in rel:
        rel = rel.split("/-/")[0]
    if rel.endswith(".git"):
        rel = rel[:-4]
    return unquote(rel)


def _normalize_project_ref(project: str, gitlab_base_url: str) -> str:
    """Strip leading/trailing space; map browser project URLs to namespace path when possible."""
    p = (project or "").strip()
    if not p:
        return p
    extracted = _project_path_from_gitlab_web_url(p, gitlab_base_url)
    if extracted is not None:
        return extracted
    return p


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
        # Runner-only endpoints (verify, delete by token, etc.) must not send PRIVATE-TOKEN.
        self._runner_only_client = httpx.Client(
            base_url=f"{self.base_url}/api/v4",
            headers={"Accept": "application/json"},
            timeout=self.timeout_seconds,
        )

    def close(self) -> None:
        self._client.close()
        self._runner_only_client.close()

    def _project_ref(self, project: str) -> str:
        """URL-encoded segment for /projects/:ref (accepts id, path, or browser project URL)."""
        return _gitlab_project_ref(_normalize_project_ref(project, self.base_url))

    def _parse_response(self, response: httpx.Response, path: str) -> Any:
        if response.status_code >= 400:
            message = f"GitLab API error {response.status_code} for {path}: {response.text}"
            if response.status_code == 404 and path.startswith("/projects/"):
                message += (
                    " Hint: Numeric project id is per-instance (use the id from this GitLab's UI "
                    "or list_projects search). For path, use exact path_with_namespace, or paste "
                    "the project web URL. Private projects without access often return 404."
                )
            raise GitLabClientError(message)
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    def _parse_text_response(self, response: httpx.Response, path: str) -> str:
        if response.status_code >= 400:
            message = f"GitLab API error {response.status_code} for {path}: {response.text}"
            if response.status_code == 404 and path.startswith("/projects/"):
                message += (
                    " Hint: Numeric project id is per-instance (use the id from this GitLab's UI "
                    "or list_projects search). For path, use exact path_with_namespace, or paste "
                    "the project web URL. Private projects without access often return 404."
                )
            raise GitLabClientError(message)
        return response.text

    def _request(self, method: str, path: str, params: dict[str, Any] | None = None) -> Any:
        response = self._client.request(method, path, params=params)
        return self._parse_response(response, path)

    def _request_form(
        self,
        method: str,
        path: str,
        *,
        data: dict[str, Any],
        params: dict[str, Any] | None = None,
    ) -> Any:
        cleaned = _clean_params(data)
        response = self._client.request(method, path, params=params, data=cleaned)
        return self._parse_response(response, path)

    def _request_runner_form(self, method: str, path: str, *, data: dict[str, Any]) -> Any:
        cleaned = _clean_params(data)
        response = self._runner_only_client.request(method, path, data=cleaned)
        return self._parse_response(response, path)

    def _request_runner_headers(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = self._runner_only_client.request(method, path, params=params, headers=headers)
        return self._parse_response(response, path)

    def _post_without_body(self, path: str) -> Any:
        response = self._client.request("POST", path)
        return self._parse_response(response, path)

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
        return self._request("GET", f"/projects/{self._project_ref(project)}")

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
            f"/projects/{self._project_ref(project)}/merge_requests",
            _clean_params(params),
        )

    def get_merge_request(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{self._project_ref(project)}/merge_requests/{mr_iid}")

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
        return self._request("GET", f"/projects/{self._project_ref(project)}/pipelines", _clean_params(params))

    def get_pipeline(self, *, project: str, pipeline_id: int) -> Any:
        return self._request("GET", f"/projects/{self._project_ref(project)}/pipelines/{pipeline_id}")

    def get_job_trace(self, *, project: str, job_id: int) -> str:
        """Plain-text CI job log (GET /projects/:id/jobs/:job_id/trace)."""
        ref = self._project_ref(project)
        path = f"/projects/{ref}/jobs/{job_id}/trace"
        response = self._client.request("GET", path)
        return self._parse_text_response(response, path)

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
        return self._request("GET", f"/projects/{self._project_ref(project)}/repository/commits", _clean_params(params))

    def get_commit(self, *, project: str, sha: str, stats: bool | None = None) -> Any:
        return self._request(
            "GET",
            f"/projects/{self._project_ref(project)}/repository/commits/{sha}",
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
            f"/projects/{self._project_ref(project)}/repository/compare",
            _clean_params({"from": from_ref, "to": to_ref, "straight": straight}),
        )

    def list_tags(self, *, project: str, page: int = 1, per_page: int = 100) -> Any:
        return self._request(
            "GET",
            f"/projects/{self._project_ref(project)}/repository/tags",
            _clean_params({"page": page, "per_page": per_page}),
        )

    def list_merge_request_commits(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{self._project_ref(project)}/merge_requests/{mr_iid}/commits")

    def get_merge_request_changes(self, *, project: str, mr_iid: int) -> Any:
        return self._request("GET", f"/projects/{self._project_ref(project)}/merge_requests/{mr_iid}/changes")

    # --- Runners API (https://docs.gitlab.com/api/runners/) ---

    def list_runners(
        self,
        *,
        scope: str | None = None,
        runner_type: str | None = None,
        status: str | None = None,
        paused: bool | None = None,
        tag_list: str | list[str] | None = None,
        version_prefix: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Any:
        params = _runner_index_params(
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return self._request("GET", "/runners", params)

    def list_all_runners(
        self,
        *,
        scope: str | None = None,
        runner_type: str | None = None,
        status: str | None = None,
        paused: bool | None = None,
        tag_list: str | list[str] | None = None,
        version_prefix: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Any:
        params = _runner_index_params(
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return self._request("GET", "/runners/all", params)

    def get_runner(self, *, runner_id: int) -> Any:
        return self._request("GET", f"/runners/{runner_id}")

    def update_runner(
        self,
        *,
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
    ) -> Any:
        data: dict[str, Any] = {
            "description": description,
            "paused": paused,
            "active": active,
            "tag_list": _join_tag_list(tag_list),
            "run_untagged": run_untagged,
            "locked": locked,
            "access_level": access_level,
            "maximum_timeout": maximum_timeout,
            "maintenance_note": maintenance_note,
        }
        return self._request_form("PUT", f"/runners/{runner_id}", data=data)

    def delete_runner(self, *, runner_id: int) -> Any:
        return self._request("DELETE", f"/runners/{runner_id}")

    def list_runner_jobs(
        self,
        *,
        runner_id: int,
        system_id: str | None = None,
        status: str | None = None,
        order_by: str | None = None,
        sort: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Any:
        params = _clean_params(
            {
                "system_id": system_id,
                "status": status,
                "order_by": order_by,
                "sort": sort,
                "page": page,
                "per_page": per_page,
            }
        )
        return self._request("GET", f"/runners/{runner_id}/jobs", params)

    def list_runner_managers(self, *, runner_id: int) -> Any:
        return self._request("GET", f"/runners/{runner_id}/managers")

    def list_project_runners(
        self,
        *,
        project: str,
        scope: str | None = None,
        runner_type: str | None = None,
        status: str | None = None,
        paused: bool | None = None,
        tag_list: str | list[str] | None = None,
        version_prefix: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Any:
        params = _runner_index_params(
            scope=scope,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return self._request("GET", f"/projects/{self._project_ref(project)}/runners", params)

    def assign_runner_to_project(self, *, project: str, runner_id: int) -> Any:
        return self._request_form("POST", f"/projects/{self._project_ref(project)}/runners", data={"runner_id": runner_id})

    def unassign_runner_from_project(self, *, project: str, runner_id: int) -> Any:
        return self._request("DELETE", f"/projects/{self._project_ref(project)}/runners/{runner_id}")

    def list_group_runners(
        self,
        *,
        group_id: int,
        runner_type: str | None = None,
        status: str | None = None,
        paused: bool | None = None,
        tag_list: str | list[str] | None = None,
        version_prefix: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> Any:
        params = _runner_index_params(
            scope=None,
            runner_type=runner_type,
            status=status,
            paused=paused,
            tag_list=tag_list,
            version_prefix=version_prefix,
            page=page,
            per_page=per_page,
        )
        return self._request("GET", f"/groups/{group_id}/runners", params)

    def create_runner_with_registration_token(
        self,
        *,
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
    ) -> Any:
        """POST /runners — uses a registration token (legacy; may return 410 if disabled)."""
        data: dict[str, Any] = {
            "token": registration_token,
            "description": description,
            "paused": paused,
            "active": active,
            "locked": locked,
            "run_untagged": run_untagged,
            "tag_list": _join_tag_list(tag_list),
            "access_level": access_level,
            "maximum_timeout": maximum_timeout,
            "maintenance_note": maintenance_note,
            "maintainer_note": maintainer_note,
        }
        return self._request_runner_form("POST", "/runners", data=data)

    def delete_runner_by_authentication_token(self, *, authentication_token: str) -> Any:
        return self._request_runner_form("DELETE", "/runners", data={"token": authentication_token})

    def verify_runner_authentication(
        self,
        *,
        authentication_token: str,
        system_id: str | None = None,
    ) -> Any:
        data: dict[str, Any] = {"token": authentication_token, "system_id": system_id}
        return self._request_runner_form("POST", "/runners/verify", data=data)

    def reset_instance_runner_registration_token(self) -> Any:
        return self._post_without_body("/runners/reset_registration_token")

    def reset_project_runner_registration_token(self, *, project: str) -> Any:
        return self._post_without_body(f"/projects/{self._project_ref(project)}/runners/reset_registration_token")

    def reset_group_runner_registration_token(self, *, group_id: int) -> Any:
        return self._post_without_body(f"/groups/{group_id}/runners/reset_registration_token")

    def reset_runner_authentication_token_by_runner_id(self, *, runner_id: int) -> Any:
        return self._post_without_body(f"/runners/{runner_id}/reset_authentication_token")

    def reset_runner_authentication_token_by_current_token(self, *, authentication_token: str) -> Any:
        return self._request_runner_form(
            "POST",
            "/runners/reset_authentication_token",
            data={"token": authentication_token},
        )

    def get_runner_job_router_discovery(self, *, authentication_token: str) -> Any:
        return self._request_runner_headers(
            "GET",
            "/runners/router/discovery",
            headers={"Runner-Token": authentication_token},
        )


def _join_tag_list(tag_list: str | list[str] | None) -> str | None:
    if tag_list is None:
        return None
    if isinstance(tag_list, list):
        return ",".join(tag_list) if tag_list else None
    return tag_list


def _runner_index_params(
    *,
    scope: str | None,
    runner_type: str | None,
    status: str | None,
    paused: bool | None,
    tag_list: str | list[str] | None,
    version_prefix: str | None,
    page: int,
    per_page: int,
) -> dict[str, Any]:
    tl = _join_tag_list(tag_list)
    return _clean_params(
        {
            "scope": scope,
            "type": runner_type,
            "status": status,
            "paused": paused,
            "tag_list": tl,
            "version_prefix": version_prefix,
            "page": page,
            "per_page": per_page,
        }
    )


def _clean_params(params: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in params.items() if value is not None}
