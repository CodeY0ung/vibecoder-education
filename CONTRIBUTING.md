# 협업 규칙

한 사람이 기능 하나와 추가 역할 하나를 맡습니다. 정보남은 1. 분석 입력·속도와 로그인·계정, 이우영은 2. 분석 품질과 관리자, 박소연은 3. 질문 도우미와 DB, 윤성혜는 4. 면접과 배포입니다. 각자 자기 기능의 백엔드, 화면, api.md 항목을 모두 맡습니다. 사람별 폴더는 [CLAUDE.md](CLAUDE.md)에 있습니다.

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

## 담당 설정과 명세 (처음 한 번)

사람별 폴더는 [CLAUDE.md](CLAUDE.md), 할 일은 [docs/specs](docs/specs/README.md)에 있습니다. 저장소 폴더에서 자기 브랜치로 옮긴 뒤 자기 파일 두 개를 복사합니다. 아래는 윤성혜 예시이며, `interview`를 자기 것으로 바꿉니다. 정보남은 `input`, 이우영은 `quality`, 박소연은 `rag`입니다.

    git switch feat/interview
    mkdir .claude -Force
    copy docs\claude-settings\interview.json .claude\settings.local.json
    copy docs\claude-settings\interview.local.md CLAUDE.local.md

- `settings.local.json`: 다른 사람만 쓰는 폴더를 Claude Code가 수정하지 못하게 합니다. 여러 사람이 함께 쓰는 `backend/apps/analysis`는 막지 않으니 `backend/apps/analysis/CLAUDE.md`의 자기 파일만 고칩니다.
- `CLAUDE.local.md`: Claude Code가 시작할 때 공통 명세, API 명세, 내 명세를 자동으로 읽습니다.

그다음 저장소 폴더에서 `claude`를 실행합니다. `/memory`에서 `CLAUDE.local.md`가 읽혔는지 확인할 수 있습니다. 첫 요청 예시입니다.

    내 명세의 첫 번째 미완료 작업을 확인해 줘. 코드를 고치기 전에 계획과 바꿀 파일, 완료 확인 방법을 먼저 보여 줘.

작업 하나가 끝날 때마다 확인 명령을 실행하고 커밋한 뒤 PR을 올립니다. 다음 작업은 `/clear`로 대화를 비우고 시작합니다.

다른 AI 도구를 쓰면 `docs/specs`의 공통, API 명세와 내 이름이나 기능 번호가 붙은 작업이 있는 명세를 직접 넣어 줍니다.
이 설정은 Claude Code의 편집 도구에 적용되는 실수 방지 장치이며, 터미널 명령이나 직접 편집까지 막지는 않습니다.

## 브랜치

| 브랜치 | 용도 | 담당자 |
| --- | --- | --- |
| `main` | 배포 기준. 직접 푸시하지 않고 PR로만 합칩니다. | 전원 |
| `feat/input` | 1. 분석 입력·속도, 로그인·계정 | 정보남 |
| `feat/quality` | 2. 분석 품질, 관리자 | 이우영 |
| `feat/rag` | 3. 질문 도우미, DB | 박소연 |
| `feat/interview` | 4. 면접, 배포 | 윤성혜 (`6y666-sh`) |

- **작업을 시작하기 전에 항상** `main`의 최신 내용을 자기 브랜치에 합칩니다. Claude Code에도 `CLAUDE.md`의 규칙으로 적용됩니다.

      git switch feat/interview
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
- 주고받는 형식은 [docs/specs/api.md](docs/specs/api.md)를 기준으로 하고, 바꿀 때는 관련 담당자에게 먼저 알립니다.
- LLM이 만든 설명과 평가에는 근거 파일과 줄 번호를 붙입니다(NFR-05).
