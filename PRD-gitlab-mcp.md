# PRD: GitLab MCP Server (FastMCP 기반, Runner 제외)

## 1) 문서 정보
- 제품명: `gitlab-mcp`
- 버전 목표: `v0.1` (MVP, Read 중심)
- 대상 환경: GitLab Self-Managed `16.x`
- 기술 스택: Python 3.11+, FastMCP, GitLab REST API v4
- 범위 제외: GitLab Runner 관련 기능 전체

## 2) 배경 / 문제 정의
현재 운영 GitLab 버전(`16.x`)에서는 GitLab 공식 MCP 서버(18.3+ 도입, 18.6+ 베타)를 직접 사용할 수 없다.
AI 클라이언트(Cursor/Codex/Claude 등)에서 프로젝트, 이슈, MR, 파이프라인 정보를 안전하게 조회/활용하기 위해 자체 MCP 서버가 필요하다.

## 3) 목표 (Goals)
- GitLab 16.x에서도 MCP 호환 클라이언트가 GitLab 데이터를 표준 방식으로 접근 가능
- 조회 중심 업무(프로젝트/이슈/MR/파이프라인 확인) 자동화
- 보안(최소 권한/토큰 보호), 운영성(로그/모니터링), 확장성(쓰기 기능 단계적 추가) 확보

## 4) 비목표 (Non-goals)
- GitLab 공식 MCP 서버 기능 완전 재현
- OAuth Dynamic Client Registration 구현
- Runner 상태/제어 관련 도구 제공
- GraphQL 중심 아키텍처 전환

## 5) 사용자 및 주요 사용 시나리오
- 개발자/리뷰어
  - 특정 프로젝트의 오픈 이슈/MR 상태를 빠르게 확인
  - MR 상세/코멘트/파이프라인 상태를 AI 질의로 조회
- 플랫폼/운영 담당자
  - API 호출 감사(누가 무엇을 조회/요청했는지)와 장애 추적

## 6) 기능 요구사항

### 6.1 MCP 서버 기본
- MCP tool 등록/노출
- 입력 파라미터 JSON 스키마 검증
- 표준 에러 응답(권한 부족, 잘못된 파라미터, 리소스 없음, 레이트리밋 등)

### 6.2 MVP Tools (Read-Only)
1. `list_projects`
   - 필터: `search`, `membership`, `owned`, `page`, `per_page`
2. `get_project`
   - 입력: `project_id` 또는 `project_path`
3. `list_issues`
   - 입력: `project`, `state`, `assignee`, `labels`, `page`, `per_page`
4. `get_issue`
   - 입력: `project`, `issue_iid`
5. `list_merge_requests`
   - 입력: `project`, `state`, `source_branch`, `target_branch`, `page`, `per_page`
6. `get_merge_request`
   - 입력: `project`, `mr_iid`
7. `list_pipelines`
   - 입력: `project`, `ref`, `status`, `page`, `per_page`
8. `get_pipeline`
   - 입력: `project`, `pipeline_id`

### 6.3 Phase 2 (Write, 선택적 확장)
- `create_issue`
- `create_issue_note`
- `create_merge_request_note`
- 기본은 비활성(Feature Flag)로 시작

## 7) 비기능 요구사항

### 7.1 보안
- 인증: GitLab PAT 기반(`read_api` 우선)
- 토큰 저장: 환경변수/시크릿 매니저, 로그 출력 금지
- 허용 GitLab 호스트 allowlist
- 민감 엔드포인트 차단 정책(초기 deny-by-default)
- 쓰기 기능은 별도 토큰 또는 별도 권한 경로 사용

### 7.2 성능
- 조회성 툴 P95 응답 시간 1.5초 이내(사내망 기준)
- 타임아웃, 재시도(지수 백오프), GitLab rate limit 대응

### 7.3 가용성/운영성
- 구조화 로그(JSON): `request_id`, `tool`, `latency_ms`, `status`
- 메트릭: 요청 수, 에러율, 외부 API 지연
- 헬스체크(HTTP 모드 시 `/healthz`)

## 8) 아키텍처 개요
- `mcp_server/`: FastMCP 엔트리, tool 등록
- `gitlab_client/`: REST 호출 래퍼(`httpx` 또는 `python-gitlab`)
- `schemas/`: Pydantic 입력/출력 모델
- `policy/`: allowlist, 권한 정책, feature flag
- `observability/`: logging/metrics/tracing

## 9) API 매핑 (GitLab v4)
- `list_projects` -> `GET /api/v4/projects`
- `get_project` -> `GET /api/v4/projects/:id`
- `list_issues` -> `GET /api/v4/projects/:id/issues`
- `get_issue` -> `GET /api/v4/projects/:id/issues/:issue_iid`
- `list_merge_requests` -> `GET /api/v4/projects/:id/merge_requests`
- `get_merge_request` -> `GET /api/v4/projects/:id/merge_requests/:merge_request_iid`
- `list_pipelines` -> `GET /api/v4/projects/:id/pipelines`
- `get_pipeline` -> `GET /api/v4/projects/:id/pipelines/:pipeline_id`

## 10) 릴리즈 계획
- Phase 0 (설계, 3~5일): 스키마/에러 모델/보안 정책 확정
- Phase 1 (MVP, 1~2주): Read tool 8개 + 로깅 + 기본 모니터링
- Phase 2 (선택, 1주): Write tool 제한 오픈 + 승인 정책 연계
- Phase 3 (고도화): 성능 튜닝, 캐싱, 호환성 테스트 확장

## 11) 수용 기준 (Acceptance Criteria)
- MCP 클라이언트에서 MVP 8개 Read tool 호출 성공
- 인증 실패/권한 부족/미존재 리소스/레이트리밋 에러가 일관된 포맷 반환
- 로그에 비밀정보(PAT/민감 헤더) 노출 없음
- 샘플 프로젝트 기준 1주간 성공률 99% 이상

## 12) 리스크 및 대응
- GitLab 16.x 편차: 인스턴스 설정 차이로 API 응답 차이 가능
  - 엔드포인트별 호환성 테스트 매트릭스 운영
- 권한 과다 부여 위험
  - `read_api` 우선, write는 분리 토큰/기능 플래그
- AI 입력 기반 오남용
  - 허용 프로젝트/그룹 범위 제한, 툴별 인자 검증 강화

## 13) 성공 지표 (KPIs)
- 주간 활성 사용자 수(내부)
- 툴 호출 성공률 / 오류율
- 평균 응답 시간 / P95
- 수동 조회 대비 시간 절감(정성/정량)

## 14) 오픈 질문
- 인증을 PAT 단일로 갈지, 서비스 계정 + 단기 토큰 구조로 갈지
- 초기 배포 형태(내부 컨테이너 vs VM 시스템 서비스)
- Write 기능 승인 절차(HITL) 적용 여부

## 참고
- GitLab 공식 문서: https://docs.gitlab.com/user/gitlab_duo/model_context_protocol/mcp_server/
