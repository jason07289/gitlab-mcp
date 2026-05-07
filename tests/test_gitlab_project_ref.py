"""Tests for URL-encoded project path handling."""

from gitlab_mcp.gitlab_client import (
    _gitlab_project_ref,
    _normalize_project_ref,
    _project_path_from_gitlab_web_url,
)


def test_numeric_id_unchanged() -> None:
    assert _gitlab_project_ref("12345") == "12345"


def test_encoded_path_unchanged() -> None:
    assert _gitlab_project_ref("group%2Fsub%2Frepo") == "group%2Fsub%2Frepo"


def test_plain_path_with_slashes_encoded() -> None:
    assert _gitlab_project_ref("solution/wne3-modern/ui/wne-ui-common") == (
        "solution%2Fwne3-modern%2Fui%2Fwne-ui-common"
    )


def test_single_segment_no_slash_unchanged() -> None:
    assert _gitlab_project_ref("my-project") == "my-project"


def test_project_web_url_with_gitlab_subpath() -> None:
    base = "http://211.197.235.102/gitlab"
    url = (
        "http://211.197.235.102/gitlab/solution/wne3-modern/ui/wne-ui-common/-/tree/main"
    )
    assert _project_path_from_gitlab_web_url(url, base) == (
        "solution/wne3-modern/ui/wne-ui-common"
    )


def test_project_web_url_gitlab_com() -> None:
    base = "https://gitlab.com"
    url = "https://gitlab.com/group/sub/repo/-/issues/1"
    assert _project_path_from_gitlab_web_url(url, base) == "group/sub/repo"


def test_project_web_url_wrong_host_returns_none() -> None:
    base = "http://211.197.235.102/gitlab"
    url = "http://other.example/gitlab/group/repo"
    assert _project_path_from_gitlab_web_url(url, base) is None


def test_normalize_project_ref_from_browser_url() -> None:
    base = "http://211.197.235.102/gitlab"
    url = "http://211.197.235.102/gitlab/a/b/-/blob/x/README.md"
    assert _normalize_project_ref(url, base) == "a/b"


def test_normalize_leaves_plain_path() -> None:
    base = "http://211.197.235.102/gitlab"
    assert _normalize_project_ref("solution/wne3-modern/ui/wne-ui-common", base) == (
        "solution/wne3-modern/ui/wne-ui-common"
    )
