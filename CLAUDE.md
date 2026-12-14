# 프로젝트 안내

서비스 이름은 바이브온(VibeOn)이다.

## 사람과 담당

팀은 기능별로 나누고(2026-12-12), 한 사람이 기능 하나와 추가 역할 하나를 맡는다(2026-12-14). 각자 자기 기능의 백엔드, 화면, `docs/specs/api.md`의 해당 항목을 모두 맡는다. 브랜치는 한 사람에 하나다.

| 사람 | 기능 | 추가 역할 | 백엔드 | 화면과 그 밖 | 브랜치 |
| --- | --- | --- | --- | --- | --- |
| 정보남 | 1. 분석 입력·속도: 저장소 가져오기(GitHub·zip·비공개), 파일 고르기, 대기열, 한도, 비용 | 로그인·계정 | `backend/apps/projects`, `backend/apps/analysis`의 1번 파일, `backend/apps/accounts`, `backend/core/auth.py` | `frontend/components/start`, `frontend/components/account`, `frontend/lib/zipFolder.ts`, `frontend/lib/analysis.ts`, `frontend/lib/loadResult.ts` | `feat/input` |
| 이우영 | 2. 분석 품질: 분석 흐름과 단계별 프롬프트, 결과 형식, 근거 줄 검증, 여러 언어 | 관리자: 사용 지표, 관리자 화면, 한도 설정 | `backend/apps/analysis`의 2번 파일, `backend/apps/admin` | `frontend/components/map`, `frontend/components/admin` | `feat/quality` |
| 박소연 | 3. 질문 도우미: 코드 검색, 답변, 근거 없음 처리, 추측 모드 | DB: Docker의 DB, 연결, 백업 | `backend/apps/rag`, DB 연결 코드 | `frontend/components/assistant`, `frontend/lib/speech.ts`, `infra/`의 DB 설정 | `feat/rag` |
| 윤성혜 (`6y666-sh`) | 4. 면접: 질문 만들기, 답변 판정, 피드백, PDF | 배포: 서버, Docker Compose, 자동 검사 | `backend/apps/interview`, `backend/apps/analysis`의 4번 파일 | `frontend/components/interview`, `frontend/components/summary`, `infra/`(DB 설정 제외), `.github/` | `feat/interview` |
| 공통 | 바꾸기 전에 팀에 알림 | - | `backend/core`(`auth.py` 제외), `backend/main.py`, `backend/apps/_template`, `backend/tests/architecture` | `frontend/components/App.tsx`, `theme`, `tour`, `feedback`, `frontend/lib/api.ts`, `frontend/lib/types/common.ts`·`index.ts`, `frontend/lib/track.ts`, `frontend/lib/mock`, `docs/` | - |

`backend/apps/analysis`의 파일별 담당(1·2·4번)은 `backend/apps/analysis/CLAUDE.md`에 있다.

## 작업 규칙

- 다른 사람이 맡은 파일은 읽을 수 있지만 수정하지 않는다. 필요하면 담당자에게 요청한다.
- `backend/apps/analysis`처럼 여러 기능이 함께 쓰는 폴더에서는 자기 기능 부분만 고친다.
- 요청받은 부분만 고친다. 요청에 없는 기능과 추상화를 만들지 않는다.
- 검사를 통과시키려고 검사를 약화하거나 건너뛰지 않는다.
- 비밀값은 커밋하지 않는다. 저장소는 공개 상태다.
- 폴더별 규칙은 `frontend/CLAUDE.md`, `backend/CLAUDE.md`, `infra/CLAUDE.md`에 있다.

## 작업을 시작할 때

- 파일을 고치기 전에 `git fetch origin`과 `git merge origin/main`으로 `main`의 최신 내용을 가져온다.
- `main` 브랜치에 있으면 고치지 말고 자기 브랜치(`feat/input`, `feat/quality`, `feat/rag`, `feat/interview`)로 옮긴다.
- 커밋하지 않은 변경이 있어 merge할 수 없거나 충돌이 나면, 변경을 버리거나 임의로 해결하지 말고 사용자에게 알린다.

## 명세

- 작업 전에 `docs/specs/README.md`, `docs/specs/api.md`, 자기 이름이나 기능 번호가 붙은 작업이 있는 명세(`frontend.md`, `backend.md`, `ai.md`, `infra.md`)를 읽는다.
- 프론트와 백엔드가 주고받는 형식은 `docs/specs/api.md`(공통 규칙과 목록)와 담당자별 `api-input.md`(정보남), `api-quality.md`(이우영), `api-rag.md`(박소연), `api-interview.md`(윤성혜)가 기준이다. 임의로 바꾸지 않고, 바꿔야 하면 사용자에게 이유를 알린다.
- 명세에 없거나 명세가 코드와 다르면 추측하지 말고 사용자에게 묻는다.
- 큰 작업은 계획을 먼저 보여 주고, 명세의 작업 하나씩 진행한다.
