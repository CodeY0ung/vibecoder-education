# 협업 규칙

팀 구성은 프론트엔드, 백엔드, AI, 인프라 각 1명입니다.

## 처음 시작하기

Node.js 22, Python 3.12, Git이 필요합니다. 명령은 Windows PowerShell 기준입니다.

    git clone https://github.com/CodeY0ung/vibecoder-education.git
    cd vibecoder-education

프론트엔드 (http://localhost:3000)

    cd frontend
    npm ci
    npm run dev

백엔드 (새 터미널, 저장소 폴더에서, http://localhost:8000/docs)

    cd backend
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements-dev.txt
    .venv\Scripts\python -m uvicorn main:app --reload

## 담당 폴더와 Claude Code 설정

담당 폴더는 [CLAUDE.md](CLAUDE.md)에 있습니다. 다른 담당의 폴더를 Claude Code가 수정하지 못하게 하려면 저장소 폴더에서 자기 역할의 설정을 한 번 복사하고, Claude Code를 저장소 폴더에서 실행합니다. 역할은 `frontend`, `backend`, `ai`, `infra`입니다.

    mkdir .claude -Force
    copy docs\claude-settings\ai.json .claude\settings.local.json

이 설정은 Claude Code의 편집 도구에 적용되는 실수 방지 장치이며, 터미널 명령이나 직접 편집까지 막지는 않습니다.

## 브랜치

| 브랜치 | 용도 | 담당자 |
| --- | --- | --- |
| `main` | 배포 기준. 직접 푸시하지 않고 PR로만 합칩니다. | 전원 |
| `feat/frontend` | 프론트엔드 | `wjdqhnam` |
| `feat/backend` | 백엔드 | `cloverky` |
| `feat/ai` | AI | `CodeY0ung` |
| `feat/infra` | 인프라 | `6y666-sh` |

- 작업을 시작할 때 `main`의 최신 내용을 자기 브랜치에 합칩니다.

      git switch feat/ai
      git fetch origin
      git merge origin/main

- PR은 작게, 자주 올립니다. 담당 브랜치에 작업을 오래 쌓아 두면 충돌이 커집니다.

## 커밋 메시지

`종류: 한 일 (요구사항 ID)` 형식으로 씁니다.

    feat: 노드 설명 생성 추가 (FR-08)

종류: `feat` 기능, `fix` 버그, `docs` 문서, `refactor` 구조 개선, `chore` 설정

## PR

- 대상 브랜치는 `main`입니다.
- 올리기 전에 `frontend`는 `npm run build`, `backend`는 `pytest`가 성공하는지 확인합니다.
- 리뷰와 담당자 승인 규칙은 구조가 자리 잡은 뒤 정합니다.

## 공통 약속

- 저장소는 공개 상태입니다. API 키, 토큰, 개인정보를 커밋하지 않습니다.
- 비밀값은 `.env.local`에 둡니다(`.gitignore`로 제외됩니다). 키를 실수로 올렸다면 파일을 지우는 것으로 끝내지 말고 키를 폐기하고 새로 발급합니다.
- 분석 결과를 주고받는 형식은 `frontend/lib/types.ts`의 `MapNode`를 기준으로 하고, 바꿀 때는 관련 담당자에게 먼저 알립니다.
- LLM이 만든 설명과 평가에는 근거 파일과 줄 번호를 붙입니다(NFR-05).
