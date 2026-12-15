# API 명세

프론트(Next.js)와 백엔드(FastAPI)가 주고받는 형식의 기준입니다. 이 문서에는 공통 규칙과 목록만 있고, 각 API의 형식은 담당자별 문서에 있습니다. 실행 중인 서버의 `/docs`는 구현된 것만 보여 주며, 계획은 이 문서가 기준입니다.

## 공통

- 기본 주소: 프론트의 `NEXT_PUBLIC_API_BASE` (로컬 `http://localhost:8000`)
- JSON 필드 이름은 **camelCase**입니다. 백엔드 스키마는 `core/schema.py`의 `ApiModel`을 상속합니다(파이썬 코드에서는 snake_case).
- 오류 응답은 `{ "detail": "사용자에게 보여 줄 한국어 문장" }`입니다. 필수 필드 누락처럼 FastAPI가 만드는 422는 `detail`이 배열입니다.
- 로그인은 세션 쿠키로 합니다. 프론트는 모든 요청에 `credentials: "include"`를 넣습니다.
- 분석(공개 저장소, zip)은 로그인한 사람만 합니다(2026-12-15, 손님은 401). 비공개 저장소는 GitHub 저장소 권한이 있는 GitHub 로그인이 필요합니다. 예시 프로젝트는 서버를 부르지 않아 로그인 없이 볼 수 있습니다.

## 목록

| 메서드와 경로 | 담당 | BC | 단계 | 상태 |
| --- | --- | --- | --- | --- |
| `GET /health` | 공통 | - | 1차 | 구현됨 |
| `POST /api/projects` | 정보남 ([api-input](api-input.md)) | `projects` | 1차 | 형식 검증만 구현 |
| `/api/auth/...`, `/api/me` | 정보남 ([api-input](api-input.md)) | `accounts` | 1차 | 예정 |
| `POST /api/analyses` | 정보남 ([api-input](api-input.md)), 결과 형식은 이우영 ([api-quality](api-quality.md)) | `analysis` | 1차 | 예정 |
| `POST /api/analyses/upload` | 정보남 ([api-input](api-input.md)) | `analysis` | 1차 | 예정 |
| `GET /api/analyses/{id}` | 정보남 ([api-input](api-input.md)), 결과 형식은 이우영 ([api-quality](api-quality.md)) | `analysis` | 1차 | 예정 |
| `DELETE /api/analyses/{id}` | 정보남 ([api-input](api-input.md)) | `analysis` | 1차 | 예정 |
| `POST /api/ask` | 박소연 ([api-rag](api-rag.md)) | `rag` | 1차 | 예정 |
| `POST /api/interview/evaluate` | 윤성혜 ([api-interview](api-interview.md)) | `interview` | 1차 | 예정 |
| `POST /api/bug-reports` | 정보남 ([api-input](api-input.md)) | `accounts` | 2차 | 초안 |
| `POST /api/events` | 이우영 ([api-quality](api-quality.md)) | `admin` | 1차 | 구현됨 (12/08) |
| `GET /api/admin/summary`, `GET /api/admin/audits` | 이우영 ([api-quality](api-quality.md)) | `admin` | 1차 | 구현됨 (12/08) |

`GET·PUT /api/me/consent`(선택 동의)는 정보남, 면접 항목 형식과 PDF는 윤성혜 담당입니다.

## 흐름

    GitHub 주소: POST /api/projects → POST /api/analyses → GET /api/analyses/{id} 반복
    zip:         POST /api/analyses/upload → GET /api/analyses/{id} 반복
    PDF 보관과 복원: 서버를 부르지 않고 브라우저에서 처리

분석이 `done`이면 프론트가 결과를 브라우저에 저장합니다.

## 담당자별 문서

| 문서 | 담당 | 내용 |
| --- | --- | --- |
| [api-input.md](api-input.md) | 정보남 | 로그인, 저장소 확인, 분석 접수·조회·삭제, 업로드, 제한값, 선택 동의, 버그 제보 |
| [api-quality.md](api-quality.md) | 이우영 | 분석 결과의 지도 형식(MapNode), 사용 지표와 관리자 |
| [api-rag.md](api-rag.md) | 박소연 | 질문 도우미 |
| [api-interview.md](api-interview.md) | 윤성혜 | 면접 항목 형식, 답변 판정, PDF 내보내기와 불러오기 |

- 자기 문서는 자기가 고칩니다. 다른 사람의 형식을 쓰는 쪽에 영향이 있으면 바꾸기 전에 알립니다.
- 이 문서(공통 규칙과 목록)는 공통이라 바꾸기 전에 팀에 알립니다.
