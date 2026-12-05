# 기능 명세: 백엔드 (`cloverky`)

먼저 읽기: [README.md](README.md), [api.md](api.md), [`backend/CLAUDE.md`](../../backend/CLAUDE.md). 담당 폴더는 `backend/apps/projects`, `backend/apps/accounts`, 작업 브랜치는 `feat/backend`입니다. 로그인 접점인 `backend/core/auth.py`의 구현도 맡습니다.

## 목표

저장소 확인, 로그인, PDF 내보내기·불러오기 API를 만듭니다. 분석·면접·검색은 AI 담당입니다.

## 지금 상태

`POST /api/projects`가 주소 형식만 검사하고 메모리에 저장합니다. `accounts`는 빈 골격이고 라우터는 `main.py`에 등록되어 있습니다. `core/auth.py`는 항상 `None`을 돌려주며, 로그인에 쓸 설정 항목은 `core/config.py`에 있습니다.

## 1차 작업 (순서대로)

- [ ] **B1. 저장소 확인** (FR-01, FR-02): GitHub API로 저장소의 존재와 접근 가능 여부를 확인합니다. `.git`이나 끝의 `/`가 붙은 주소도 정리합니다.
  - `app/ports/output.py`에 추상 클래스, `adapter/outbound`에 GitHub 구현을 둡니다. 라이브러리는 `requirements.txt`에 추가합니다.
  - 완료: [api.md](api.md)의 401·404·422·502가 한국어 `detail`로 나옵니다. 테스트는 가짜 구현으로 네트워크 없이 통과합니다.
- [ ] **B2. PDF 내보내기·불러오기** (FR-29): `POST /api/projects/export`, `import`. 로그인과 무관하므로 먼저 만들 수 있습니다.
  - 완료: 내보낸 PDF를 불러오면 보낸 `ProjectArchive`와 같습니다(자동 테스트). 한글이 깨지지 않습니다. 다른 PDF, 깨진 파일, 큰 파일은 422·413입니다.
- [ ] **B3. DB와 GitHub 로그인** (FR-25, FR-26): 사용자 저장, 세션 쿠키(`HttpOnly`, `Secure`), `GET /api/me`, 로그아웃, `core/auth.py` 구현. OAuth `state`를 검사합니다.
  - 완료: 처음 로그인하면 가입되고, `get_current_user`가 AI 코드에서 동작합니다.
- [ ] **B4. 비공개 저장소 권한** (FR-22, NFR-06): GitHub 저장소 읽기 권한을 받습니다. 사용자가 고른 저장소만 읽기 전용으로 허용할 수 있는 GitHub App을 우선 검토합니다.
  - 토큰은 암호화해 보관하고 응답과 로그에 남기지 않습니다. 다른 사용자의 권한으로는 접근할 수 없습니다.
- [ ] **B5. Google·카카오 로그인** (FR-25)
- [ ] **B6. 탈퇴** (FR-27): 계정 정보와 저장한 토큰을 삭제합니다.

## 2차

버그 제보(FR-28), 사용량 관리(FR-24, NFR-07)

## 다른 담당과의 접점

- 프론트: [api.md](api.md)의 형식을 지킵니다. 스키마는 `core/schema.py`의 `ApiModel`을 상속합니다.
- AI: `apps/analysis`를 import하지 않습니다. 로그인 정보는 `core/auth.py`로만 넘깁니다. PDF에 담는 `Analysis` 형식이 바뀌면 서로 알립니다.
- 인프라: OAuth 콜백 주소, DB, 비밀값을 12/07에 함께 정합니다. 새 환경 변수는 `core/config.py`와 `backend/.env.example`에 추가합니다.

## 확인 방법

    cd backend
    .venv\Scripts\python -m pytest -q

`uvicorn main:app --reload` 후 http://localhost:8000/docs 에서 요청해 봅니다.