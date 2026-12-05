# 협업 규칙

팀 구성은 프론트엔드, 백엔드, AI, 인프라 각 1명입니다.

## 처음 시작하기

Node.js 22와 Git이 필요합니다.

    git clone https://github.com/CodeY0ung/vibecoder-education.git
    cd vibecoder-education
    npm ci
    npm run dev

http://localhost:3000 을 엽니다.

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

## PR과 리뷰

- 대상 브랜치는 `main`입니다.
- 다른 팀원 1명의 승인을 받고, 자동 빌드 검사가 통과한 뒤 합칩니다.
- 올리기 전에 `npm run build`가 성공하는지 확인합니다.

## 공통 약속

- 저장소는 공개 상태입니다. API 키, 토큰, 개인정보를 커밋하지 않습니다.
- 비밀값은 `.env.local`에 둡니다(`.gitignore`로 제외됩니다). 키를 실수로 올렸다면 파일을 지우는 것으로 끝내지 말고 키를 폐기하고 새로 발급합니다.
- 분석 결과를 주고받는 형식은 `lib/types.ts`의 `MapNode`를 기준으로 하고, 바꿀 때는 관련 담당자에게 먼저 알립니다.
- LLM이 만든 설명과 평가에는 근거 파일과 줄 번호를 붙입니다(NFR-05).
