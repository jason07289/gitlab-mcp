# gitlab-mcp

GitLab 16.x용 **Read-only** FastMCP 서버. 프로젝트·MR·파이프라인·커밋 조회와, 버그 기여 요약·릴리즈 노트 초안 생성에 맞춰져 있습니다.

## 노출 Tool (MCP)

모든 tool은 GitLab REST API `GET`만 사용합니다.

| Tool | 설명 |
|------|------|
| `list_projects` | 토큰으로 접근 가능한 프로젝트 목록 (`search`, `membership`, `owned`, 페이징) |
| `get_project` | 프로젝트 상세 (`project_id` 또는 URL 인코딩된 `project_path`) |
| `list_merge_requests` | 프로젝트 MR 목록 (`state`, 브랜치, `labels`, `merged_after`/`merged_before`, 페이징) |
| `get_merge_request` | 단일 MR 상세 (`project`, `mr_iid`) |
| `list_pipelines` | 파이프라인 목록 (`ref`, `status`, 페이징) |
| `get_pipeline` | 단일 파이프라인 상세 (`project`, `pipeline_id`) |
| `list_commits` | 커밋 이력 (`ref_name`, `since`/`until`, `path`, `with_stats`, 페이징) |
| `get_commit` | 단일 커밋 상세 (`project`, `sha`, 선택 `stats`) |
| `compare_commits` | 두 ref(브랜치/태그/SHA) 비교 (`from_ref`, `to_ref`, 선택 `straight`) |
| `summarize_bugfix_contribution` | 기간 내 bugfix 추정 커밋으로 기여자·컴포넌트 요약 (키워드·경로 규칙 옵션) |
| `generate_release_notes` | **기간 내 커밋** 기준 고객용 릴리즈 노트 마크다운 초안 (`since`, `until`, 선택 `ref_name`, 카테고리/merge 커밋 제외 옵션) |

## Requirements
- Python 3.11+
- GitLab Personal Access Token (`read_api` 권장)

## Install
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Configuration
Environment variables:
- `GITLAB_BASE_URL` (default: `https://gitlab.com`)
- `GITLAB_TOKEN` (required for private resources)
- `GITLAB_TIMEOUT_SECONDS` (default: `15`)
- `GITLAB_DEFAULT_PER_PAGE` (default: `20`)
- `GITLAB_MAX_PER_PAGE` (default: `100`)

Example:
```bash
export GITLAB_BASE_URL="https://gitlab.example.com"
export GITLAB_TOKEN="<your_pat>"
```

## Run
```bash
gitlab-mcp
```

## Cursor MCP config example
```json
{
  "mcpServers": {
    "gitlab-mcp-local": {
      "command": "gitlab-mcp"
    }
  }
}
```

## Notes
- `project` 인자는 GitLab API 규칙에 맞게 **URL 인코딩된 경로**를 사용합니다 (예: `group%2Frepo`).
- GitLab Runner 관련 tool은 포함하지 않습니다.
- 쓰기 API는 호출하지 않습니다.
