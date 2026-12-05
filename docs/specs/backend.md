# 기능 명세: 백엔드 (`cloverky`)

먼저 읽기: [README.md](README.md), [api.md](api.md), [`backend/CLAUDE.md`](../../backend/CLAUDE.md). 담당 폴더는 `backend/apps/projects`, `backend/apps/accounts`, 작업 브랜치는 `feat/backend`입니다.

## 목표

저장소 입력을 확인하는 API와, 이후의 계정·운영 기능을 맡습니다. 분석·면접·검색은 AI 담당입니다.

## 지금 상태

`POST /api/projects`가 주소 형식만 검사하고 메모리에 저장합니다. `accounts`는 빈 골격이며 라우터는 `main.py`에 이미 등록되어 있습니다.

## 1차 작업

- [ ] **B1. 저장소 확인** (FR-01, FR-02): GitHub API로 저장소가 있고 공개인지 확인합니다.
  - `app/ports/output.py`에 확인용 추상 클래스, `adapter/outbound`에 GitHub 구현을 둡니다. HTTP 라이브러리는 `requirements.txt`에 추가합니다.
  - 완료: 없는 저장소·비공개는 404, GitHub 호출 실패와 호출 한도 초과는 502, 각각 한국어 `detail`. 테스트는 가짜 구현으로 네트워크 없이 통과합니다.
  - 토큰이 있으면 `core/config.py`의 `github_token`을 씁니다.
- [ ] **B2. 입력 다듬기** (FR-01): `.git`이나 끝의 `/`가 붙은 주소도 같은 저장소로 정리합니다.
- [ ] **B3. 배포 점검**: 인프라 담당과 함께 배포 환경에서 `/health`, CORS, 환경 변수를 확인합니다.

## 1차에 함께 정할 것

분석 요청 횟수 제한(FR-24의 일부, 비용 보호)은 AI 담당과 위치를 정합니다. 공통 미들웨어로 만들면 `backend/core` 변경이므로 팀에 알립니다.

## 2차

- [ ] **B4. 소셜 로그인·가입·탈퇴** (FR-25~27): GitHub, Google, 카카오. DB 선택이 필요합니다.
- [ ] **B5. 비공개 저장소 권한** (FR-22, NFR-06): 본인이 허용한 저장소만. AI의 분석에 접근 권한을 넘기는 방식은 `api.md`에 먼저 적습니다.
- [ ] **B6. 버그 제보** (FR-28)
- [ ] **B7. zip 업로드** (FR-01): 분석과 이어지므로 AI 담당과 형식을 먼저 정합니다.
- [ ] **B8. 사용량 관리** (FR-24, NFR-07)

1차를 일찍 끝내면 B4의 설계(DB, 로그인 흐름)를 먼저 시작합니다.

## 다른 담당과의 접점

- 프론트: [api.md](api.md)의 형식을 지킵니다. 요청·응답 스키마는 `core/schema.py`의 `ApiModel`을 상속합니다.
- AI: `apps/analysis`를 import하지 않습니다. 필요한 것은 API 형식으로 정합니다.
- 인프라: 새 환경 변수는 `core/config.py`와 `backend/.env.example`에 추가하고 알립니다.

## 확인 방법

    cd backend
    .venv\Scripts\python -m pytest -q

`uvicorn main:app --reload` 후 http://localhost:8000/docs 에서 요청해 봅니다.
