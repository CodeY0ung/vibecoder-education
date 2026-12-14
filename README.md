# 바이브온 (VibeOn)

내 프로젝트를 큰 구조부터 코드까지 내려가며 면접에서 설명할 수 있게 연습하는 화면입니다.

## 구조와 실행

- `frontend/`: Next.js 화면
- `backend/`: FastAPI (클린 아키텍처)
- `infra/`: 배포 설정

실행 방법은 [CONTRIBUTING.md](CONTRIBUTING.md), 기능·API 명세는 [docs/specs](docs/specs/README.md)를 봅니다.

## 음성 질문 (시연판)

지도 화면 오른쪽 아래의 "말로 물어보기"를 누릅니다. 답변은 `frontend/lib/answers.ts`에 준비된 것만 나옵니다.
음성 인식은 Chrome, Edge 같은 지원 브라우저와 마이크 권한이 필요합니다.

## 면접관 모드 (시연판)

상단의 "면접관 모드"에서 시작합니다. 답변은 `frontend/lib/interview.ts`의 핵심 단어로 판정하며, 문장의 뜻을 이해하지는 않습니다.

## 튜토리얼

처음 접속하면 둘러보기, 음성 질문, 면접관 모드를 차례로 해 보는 튜토리얼이 열립니다. 상단의 "튜토리얼"로 다시 볼 수 있습니다.

## 현재 범위

- 기획서는 [docs/PLANNING.md](docs/PLANNING.md)에 있습니다.
- 화면은 아직 백엔드를 호출하지 않습니다. 저장소 분석, LLM, RAG는 연결되어 있지 않습니다.
- 모든 내용은 `frontend/lib/data.ts`의 예시 프로젝트 "모여봐"입니다.
- 준비 상태는 브라우저 localStorage에 저장됩니다.
- 실제 분석을 붙일 때는 `frontend/lib/types/map.ts`의 `MapNode` 형태로 결과를 만들면 화면을 그대로 쓸 수 있습니다.
