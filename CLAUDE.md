# 프로젝트 안내

서비스 이름은 바이브온(VibeOn)이다.

## 기능과 담당

팀은 기능별로 나눈다(2026-12-12). 각 담당자가 자기 기능의 백엔드, 화면, `docs/specs/api.md`의 해당 항목을 모두 맡는다.

| 기능 | 하는 일 | 백엔드 | 화면 | 담당 | 브랜치 |
| --- | --- | --- | --- | --- | --- |
| 1. 분석 입력·속도 | 저장소 가져오기(GitHub·zip·비공개), 파일 고르기, 대기열, 한도, 비용 | `backend/apps/projects`, `backend/apps/analysis`의 수집·대기열·한도 부분 | `frontend/components/start` | 정보남 | `feat/input` |
| 2. 분석 품질 | 분석 흐름과 단계별 프롬프트, 결과 형식, 근거 줄 검증, 여러 언어 | `backend/apps/analysis`의 흐름·프롬프트·결과 검사 부분 | `frontend/components/map` | 이우영 | `feat/quality` |
| 3. 질문 도우미 | 코드 검색, 답변, 근거 없음 처리, 추측 모드 | `backend/apps/rag` | `frontend/components/assistant`, `frontend/lib/speech.ts` | 박소연 | `feat/rag` |
| 4. 면접 | 질문 만들기, 답변 판정, 피드백, PDF | `backend/apps/interview`, `backend/apps/analysis/app/question_builder.py`, `question_prompts.py` | `frontend/components/interview`, `frontend/components/summary` | 윤성혜 (`6y666-sh`) | `feat/interview` |
| 관리자 | 사용 지표, 관리자 화면, 한도 설정 | `backend/apps/admin` | `frontend/components/admin` | 이우영 | `feat/quality` |
| 계정과 로그인 | 로그인, 가입, 탈퇴 | `backend/apps/accounts`, `backend/core/auth.py` | `frontend/components/account` | `cloverky` | `feat/backend` |
| 배포 | 배포, 자동 검사 | `infra/`, `.github/` | - | `6y666-sh` | `feat/infra` |
| 공통 | 바꾸기 전에 팀에 알림 | `backend/core`, `backend/main.py`, `backend/apps/_template`, `backend/tests/architecture` | `frontend/components/App.tsx`, 그 밖의 `frontend/components`, `frontend/lib/api.ts`, `frontend/lib/types.ts`, `frontend/lib/mock` | 전원 | - |

`docs/`도 공통이다.

## 작업 규칙

- 다른 기능의 파일은 읽을 수 있지만 수정하지 않는다. 필요하면 담당자에게 요청한다.
- `backend/apps/analysis`처럼 여러 기능이 함께 쓰는 폴더에서는 자기 기능 부분만 고친다.
- 요청받은 부분만 고친다. 요청에 없는 기능과 추상화를 만들지 않는다.
- 검사를 통과시키려고 검사를 약화하거나 건너뛰지 않는다.
- 비밀값은 커밋하지 않는다. 저장소는 공개 상태다.
- 폴더별 규칙은 `frontend/CLAUDE.md`, `backend/CLAUDE.md`, `infra/CLAUDE.md`에 있다.

## 작업을 시작할 때

- 파일을 고치기 전에 `git fetch origin`과 `git merge origin/main`으로 `main`의 최신 내용을 가져온다.
- `main` 브랜치에 있으면 고치지 말고 담당 브랜치(`feat/input`, `feat/quality`, `feat/rag`, `feat/interview`, `feat/backend`, `feat/infra`)로 옮긴다.
- 커밋하지 않은 변경이 있어 merge할 수 없거나 충돌이 나면, 변경을 버리거나 임의로 해결하지 말고 사용자에게 알린다.

## 명세

- 작업 전에 `docs/specs/README.md`, `docs/specs/api.md`, 자기 기능 번호가 붙은 작업이 있는 명세(`frontend.md`, `backend.md`, `ai.md`, `infra.md`)를 읽는다.
- 프론트와 백엔드가 주고받는 형식은 `docs/specs/api.md`가 기준이다. 임의로 바꾸지 않고, 바꿔야 하면 사용자에게 이유를 알린다.
- 명세에 없거나 명세가 코드와 다르면 추측하지 말고 사용자에게 묻는다.
- 큰 작업은 계획을 먼저 보여 주고, 명세의 작업 하나씩 진행한다.
