# PRD: GitLab MCP Server (Read-Only 분석/릴리즈노트 중심)

## 1) 문서 정보
- 제품명: `gitlab-mcp`
- 버전 목표: `v0.2` (분석/요약 기능 포함 MVP)
- 대상 환경: GitLab Self-Managed `16.x`
- 기술 스택: Python 3.11+, FastMCP, GitLab REST API v4
- 범위 제외: GitLab Runner, 모든 Write API

## 2) 배경 / 문제 정의
개발자는 로컬에서 Git으로 `commit`, `push`를 수행하고, MCP는 조회/분석 보조 역할만 수행한다.
핵심 니즈는 단순 조회가 아니라 다음 2가지다.
- Git 기록 기반 팀 생산성/기여도 분석
- **기간 내 커밋** 기반 고객용 릴리즈 노트 초안 생성

따라서 MCP는 Read-Only 데이터를 수집하고, 그 데이터를 바탕으로 분석 결과를 구조적으로 반환해야 한다.

## 3) 제품 목표 (Goals)
- 모든 기능을 Read-Only로 제공한다.
- 커밋/MR 이력을 바탕으로 팀 기여도 분석을 자동화한다.
- "최근 한 달 버그 수정 기여자"와 "주요 수정 컴포넌트"를 요약할 수 있다.
- 지정 기간(`since`/`until`)의 커밋 이력으로 고객용 릴리즈 노트 초안을 생성할 수 있다.
- 최소 권한(`read_api`) 원칙으로 안전하게 운영한다.

## 4) 비목표 (Non-Goals)
- 이슈/MR 생성, 코멘트 작성 등 모든 쓰기 기능
- 릴리즈 객체 생성/수정 API 호출
- Runner 관련 조회/제어
- GitLab 공식 MCP 기능 1:1 재현

## 5) 핵심 사용자 시나리오
- 팀장/리드: "최근 한 달간 가장 많은 버그를 수정한 개발자와 주요 수정 컴포넌트를 요약해줘."
- PM/CS: "지난 스프린트(기간) 동안 들어간 커밋 기준으로 고객용 릴리즈 노트를 작성해줘."
- 개발자: 특정 기간/브랜치에서 커밋 추세와 변경 파일 분포를 빠르게 확인한다.

## 6) 기능 요구사항

### 6.1 공통
- 모든 MCP tool은 GET 기반 Read-Only 데이터만 사용
- 입력 스키마 검증(Pydantic), 표준 에러 포맷 제공
- 응답 포맷
  - 성공: `{ "ok": true, "data": ... }`
  - 실패: `{ "ok": false, "error": { "type": "...", "message": "..." } }`

### 6.2 데이터 수집 Tool (기반)
1. `list_projects`
2. `get_project`
3. `list_merge_requests`
4. `get_merge_request`
5. `list_pipelines`
6. `get_pipeline`
7. `list_commits`
8. `get_commit`
9. `compare_commits`

### 6.3 분석/요약 Tool (핵심)
10. `summarize_bugfix_contribution`
- 목적: 기간 내 버그성 변경의 기여자/컴포넌트 분석
- 필수 입력: `project`, `since`, `until`
- 선택 입력: `branch`, `bug_keywords`, `component_path_rules`, `top_n`
- 출력:
  - `top_contributors` (작성자별 bugfix 추정 건수)
  - `top_components` (경로/모듈별 수정 빈도)
  - `evidence_samples` (근거 커밋/MR 링크)

11. `generate_release_notes`
- 목적: 기간 내 커밋 기반 고객용 릴리즈 노트 마크다운 초안 작성
- 필수 입력: `project`, `since`, `until` (ISO-8601)
- 선택 입력: `ref_name`(브랜치/태그), `categories`, `audience`, `max_items_per_category`, `max_commits_to_scan`, `include_merge_commits`
- 출력:
  - `release_notes_markdown`
  - `included_commits` (분류에 포함된 커밋)
  - `excluded_commits` (merge/chore/카테고리 한도 등 제외 사유)

### 6.4 분석 로직 요구사항
- 버그 수정 판별 기준(초기 규칙 기반)
  - MR/커밋 제목에 `fix`, `bug`, `hotfix`, `defect` 키워드
  - 레이블 `bug`, `type::bug` 존재 시 가중치 상향
- 컴포넌트 집계
  - 변경 파일 경로를 상위 디렉터리 또는 사전 정의된 매핑 룰로 집계
- 릴리즈 노트 분류
  - 카테고리 예: `Features`, `Fixes`, `Performance`, `Docs`, `Others`
  - 고객 노출 부적합 항목(chore/internal-only)은 옵션으로 제외 가능

## 7) API 매핑 (GitLab v4, Read-Only)
- `GET /api/v4/projects`
- `GET /api/v4/projects/:id`
- `GET /api/v4/projects/:id/merge_requests`
- `GET /api/v4/projects/:id/merge_requests/:merge_request_iid`
- `GET /api/v4/projects/:id/repository/commits`
- `GET /api/v4/projects/:id/repository/commits/:sha`
- `GET /api/v4/projects/:id/repository/compare`
- (선택) `GET /api/v4/projects/:id/repository/tags` — 태그 조회가 필요한 별도 시나리오용
- `GET /api/v4/projects/:id/merge_requests/:merge_request_iid/commits`
- `GET /api/v4/projects/:id/merge_requests/:merge_request_iid/changes` (버전별 대체 endpoint 허용)

## 8) 비기능 요구사항

### 8.1 보안
- PAT + 최소 권한 `read_api`
- 토큰/민감 헤더 마스킹, 로그 출력 금지
- 허용 GitLab 호스트/프로젝트 allowlist
- Read-Only endpoint 외 호출 차단

### 8.2 성능
- 일반 조회 P95 1.5초 이내
- 분석 tool P95 5초 이내(기간 30일, 중형 프로젝트 기준)
- pagination/배치 조회/캐시(짧은 TTL)로 대량 데이터 대응

### 8.3 운영성
- 구조화 로그: `request_id`, `tool`, `latency_ms`, `status`
- 분석 결과에 근거 메타데이터(사용한 기간, 수집 건수) 포함
- 헬스체크 및 에러 분류 표준화

## 9) 릴리즈 계획
- Phase 0 (설계, 2~3일)
  - 분석 기준(버그 키워드/컴포넌트 룰/카테고리) 합의
- Phase 1 (1주)
  - 데이터 수집 Tool 9개 안정화
- Phase 2 (1주)
  - `summarize_bugfix_contribution` 구현
- Phase 3 (1주)
  - `generate_release_notes` 구현 및 출력 템플릿 고도화

## 10) 수용 기준 (Acceptance Criteria)
- 모든 기능이 Read-Only로 동작한다.
- 다음 프롬프트를 재현 가능한 수준으로 지원한다.
  - "최근 한 달간 가장 많은 버그를 수정한 개발자와 주요 수정 컴포넌트 요약"
  - "지정 기간의 커밋 기반 고객용 릴리즈 노트 작성"
- 결과에 근거 데이터(`included_commits`, `excluded_commits`, 샘플 커밋)가 포함된다.
- 인증 실패/권한 부족/리소스 없음/레이트리밋 에러를 일관 포맷으로 반환한다.

## 11) 리스크 및 대응
- 버그 수정 판별의 휴리스틱 오탐/누락
  - 대응: 키워드+레이블+옵션 필터 조합, 사용자 커스텀 룰 허용
- 대규모 저장소에서 분석 지연
  - 대응: 기간 제한 기본값, pagination, 캐시 적용
- 팀별 컴포넌트 경로 체계 차이
  - 대응: 프로젝트별 `component_path_rules` 설정 지원

## 12) 성공 지표 (KPI)
- 분석/릴리즈노트 tool 주간 사용량
- 분석 결과 사용자 만족도(정확도 체감)
- 수동 보고서 작성 시간 절감

## 참고
- GitLab REST API: https://docs.gitlab.com/ee/api/
- Commits API: https://docs.gitlab.com/ee/api/commits.html
- Merge Requests API: https://docs.gitlab.com/ee/api/merge_requests.html
- Repositories Compare API: https://docs.gitlab.com/ee/api/repositories.html#compare-branches-tags-or-commits
