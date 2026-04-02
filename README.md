# gitlab-mcp

FastMCP server for GitLab 16.x focused on read-only developer workflows.

## Features (MVP)
- `list_projects`
- `get_project`
- `list_issues`
- `get_issue`
- `list_merge_requests`
- `get_merge_request`
- `list_pipelines`
- `get_pipeline`

## Requirements
- Python 3.11+
- GitLab Personal Access Token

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
- Project path must be URL-encoded when used as `project` (for example `group%2Frepo`).
- This server currently does not include GitLab Runner tools.
