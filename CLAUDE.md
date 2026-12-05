# 프로젝트 안내

서비스 이름은 바이브온(VibeOn)이다.

## 폴더와 담당

| 폴더 | 내용 | 담당 |
| --- | --- | --- |
| `frontend/` | Next.js 화면 | `wjdqhnam` (프론트) |
| `backend/apps/projects`, `backend/apps/accounts`, `backend/core/auth.py` | 프로젝트 입력, 계정과 로그인 | `cloverky` (백엔드) |
| `backend/apps/analysis`, `interview`, `rag` | 저장소 분석, 면접, 검색 | `CodeY0ung` (AI) |
| `infra/`, `.github/` | 배포, 자동 검사 | `6y666-sh` (인프라) |
| `backend/core`, `backend/main.py`, `backend/apps/_template`, `backend/tests/architecture`, `docs/` | 공통 | 바꾸기 전에 팀에 알림 |

## 작업 규칙

- 다른 담당의 폴더는 읽을 수 있지만 수정하지 않는다. 필요하면 담당자에게 요청한다.
- 요청받은 부분만 고친다. 요청에 없는 기능과 추상화를 만들지 않는다.
- 검사를 통과시키려고 검사를 약화하거나 건너뛰지 않는다.
- 비밀값은 커밋하지 않는다. 저장소는 공개 상태다.
- 폴더별 규칙은 `frontend/CLAUDE.md`, `backend/CLAUDE.md`, `infra/CLAUDE.md`에 있다.

## 작업을 시작할 때

- 파일을 고치기 전에 `git fetch origin`과 `git merge origin/main`으로 `main`의 최신 내용을 가져온다.
- `main` 브랜치에 있으면 고치지 말고 담당 브랜치(`feat/frontend`, `feat/backend`, `feat/ai`, `feat/infra`)로 옮긴다.
- 커밋하지 않은 변경이 있어 merge할 수 없거나 충돌이 나면, 변경을 버리거나 임의로 해결하지 말고 사용자에게 알린다.

## 명세

- 작업 전에 `docs/specs/README.md`, `docs/specs/api.md`, 자기 담당 명세(`frontend.md`, `backend.md`, `ai.md`, `infra.md`)를 읽는다.
- 프론트와 백엔드가 주고받는 형식은 `docs/specs/api.md`가 기준이다. 임의로 바꾸지 않고, 바꿔야 하면 사용자에게 이유를 알린다.
- 명세에 없거나 명세가 코드와 다르면 추측하지 말고 사용자에게 묻는다.
- 큰 작업은 계획을 먼저 보여 주고, 명세의 작업 하나씩 진행한다.
