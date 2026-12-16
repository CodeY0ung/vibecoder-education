# 기능 명세: 저장소 확인, 로그인·계정, 관리자

먼저 읽기: [README.md](README.md), [api.md](api.md), [`backend/CLAUDE.md`](../../backend/CLAUDE.md). `backend/apps/projects`, `backend/apps/accounts`, 로그인 접점인 `backend/core/auth.py`는 정보남(`feat/input`), 사용 지표와 관리자(`backend/apps/admin`)는 이우영(`feat/quality`), DB 저장은 박소연(`feat/rag`) 담당입니다. 각 작업에 담당을 붙였습니다.

## 목표

저장소 확인과 로그인 API를 만듭니다. 분석은 1·2번, 질문 도우미는 3번, 면접과 PDF는 4번 담당입니다.

## 지금 상태

`POST /api/projects`가 주소 형식만 검사하고 메모리에 저장합니다. `accounts`에 GitHub 로그인이 있고(2026-12-08, AI 담당이 추가), `core/auth.py`가 세션 쿠키를 읽습니다. 회원, 세션, GitHub 토큰은 `core/store`(박소연, SQLite `backend/data/app.sqlite3`)에 두어 서버를 다시 시작해도 로그인이 유지됩니다(2026-12-16). Google·카카오 로그인도 있습니다.

## 1차 작업 (순서대로)

- [ ] **B1. 저장소 확인** [기능 1] (FR-01, FR-02): GitHub API로 저장소의 존재, 접근 가능 여부, 크기를 확인합니다. `.git`이나 끝의 `/`가 붙은 주소도 정리합니다.
  - `app/ports/output.py`에 추상 클래스, `adapter/outbound`에 GitHub 구현을 둡니다. 라이브러리는 `requirements.txt`에 추가합니다.
  - 완료: [api.md](api.md)의 401·404·422·502가 한국어 `detail`로 나옵니다. 테스트는 가짜 구현으로 네트워크 없이 통과합니다.
- [x] **B2. DB와 GitHub 로그인** [로그인·계정, DB는 박소연] (FR-25, FR-26): 사용자 저장, 세션 쿠키(`HttpOnly`, `Secure`), `GET /api/me`, 로그아웃, `core/auth.py` 구현. OAuth `state`를 검사합니다.
  - 된 것(12/08): GitHub 로그인, 세션 쿠키, `GET`·`DELETE /api/me`, 로그아웃, `state` 검사. 콜백 주소는 `BACKEND_BASE_URL`로 만듭니다. GitHub 토큰은 그 사용자의 살아 있는 세션이 하나도 없으면(로그아웃, 세션 만료) 지웁니다(2026-12-15 결정).
  - 된 것(12/16): `core/auth.py`가 `core/store`로 회원·세션·토큰을 저장합니다. 세션 번호는 해시로, 토큰은 `TOKEN_ENCRYPTION_KEY`로 암호화해 둡니다. 실제 GitHub 로그인 → 서버 재시작 후에도 로그인 유지 → 로그아웃하면 세션과 토큰 삭제(회원은 탈퇴까지 유지)를 확인. 테스트는 메모리 DB(`tests/conftest.py`). 남은 것: 배포 서버에 `TOKEN_ENCRYPTION_KEY`와 `backend/data` 볼륨(`infra/db/README.md`).
  - 완료: 처음 로그인하면 가입되고, `get_current_user`가 AI 코드에서 동작합니다.
- [x] **B3. 비공개 저장소 권한** [기능 1, 로그인·계정] (FR-22, NFR-06): GitHub 저장소 읽기 권한을 받습니다. 사용자가 고른 저장소만 읽기 전용으로 허용할 수 있는 GitHub App을 우선 검토합니다.
  - 된 것(12/08): OAuth App의 `repo` 권한으로 받습니다. 이 권한은 읽기만 따로 받을 수 없어 쓰기까지 포함합니다. 토큰은 응답과 로그에 넣지 않습니다. 토큰 암호화 보관은 12/16에 반영(B2).
  - 된 것(12/16): `GITHUB_APP_SLUG`·`GITHUB_APP_CLIENT_ID`·`GITHUB_APP_CLIENT_SECRET`이 있으면 비공개 저장소 연결(`?repo=1`)은 GitHub App(저장소 내용 읽기 전용)으로 로그인하고, App을 설치하지 않은 사람은 저장소를 고르는 GitHub 화면으로 보냅니다. 고른 저장소만 읽고, 고르지 않은 비공개 저장소는 404인 것을 실제 GitHub로 확인. 값이 없으면 전처럼 OAuth App의 `repo` 권한을 씁니다. App 설정: 콜백은 GitHub 로그인과 같은 주소, "Request user authorization (OAuth) during installation" 켬, 토큰 만료 끔, 웹훅 끔. 남은 것: 배포용 App(콜백=서버 주소, Any account).
  - 토큰은 암호화해 보관하고 응답과 로그에 남기지 않습니다. 다른 사용자의 권한으로는 접근할 수 없습니다.
- [x] **B4. Google·카카오 로그인** [로그인·계정] (FR-25)
  - 된 것(12/15): Google(`openid profile`), 카카오(`profile_nickname`)로 로그인과 가입. 이름과 id만 받고 두 곳의 토큰은 보관하지 않습니다(GitHub 토큰 자리에 들어가지 않게). 로컬 앱으로 실제 로그인 확인. 남은 것: 배포용 앱(콜백=서버 주소), Google 동의 화면 게시. Google·카카오는 GitHub이 없는 사용자를 위한 로그인이라 비공개 저장소는 지원하지 않습니다(2026-12-15 결정, 화면의 "비공개 저장소 연결"은 GitHub 계정에만 보임).
- [x] **B5. 탈퇴** [로그인·계정] (FR-27): 계정 정보와 저장한 토큰을 삭제합니다.
  - 된 것(12/15): `DELETE /api/me`가 그 사용자의 모든 세션(토큰 포함)과 동의 기록을 지웁니다. 화면은 확인 후 탈퇴하고 이 브라우저의 비공개 프로젝트를 지웁니다. 12/16부터 DB의 회원, 세션, 토큰도 함께 지웁니다(`delete_member`, 테스트로 확인).
- [ ] **B6. 사용자별 요청 제한** [기능 1]: 분석 요청의 횟수와 간격을 제한합니다. 위치(공통 미들웨어 등)는 2번 담당과 함께 정합니다.
  - 된 것(12/15): 로그인한 사용자는 계정과 주소를 둘 다 세어 어느 하나라도 시간당 한도를 넘으면 429(계정을 여러 개 만들어 한도를 늘리지 못하게). 손님은 주소로 셉니다. 남은 것: 요청 간격 제한, 위치 결정.

## 2차

버그 제보(FR-28), 사용량 관리(FR-24, NFR-07)

## 사용 지표와 관리자 (12/08, AI 담당이 추가, 담당 이우영)

`backend/core/metrics.py`가 숫자만 SQLite 파일에 남기고, `apps/admin`이 화면 이벤트 접수와 관리자용 집계를 맡습니다. 형식은 [api.md](api-quality.md#사용-지표와-관리자-페이지-2026-12-08-추가). 관리자는 환경 변수 `ADMIN_USERS`(쉼표로 구분한 사용자 `id`)로 정합니다. 선택 동의와 원문 보관은 `core/consent.py`, 관리자가 바꾸는 한도와 하루 비용 상한은 같은 파일의 설정 표에 있습니다. 남은 것: 학습용 데이터의 개인정보 제거와 내보내기(학습 방식이 정해진 뒤), DB로 옮기기. 설정 변경은 등록된 관리자가 둘 이상이면 다른 관리자의 승인을 받아야 반영됩니다.

## 다른 담당과의 접점

- 프론트: [api.md](api.md)의 형식을 지킵니다. 스키마는 `core/schema.py`의 `ApiModel`을 상속합니다.
- AI: `apps/analysis`를 import하지 않습니다. 로그인 정보는 `core/auth.py`로만 넘깁니다.
- 인프라: OAuth 콜백 주소, DB, 비밀값을 12/07에 함께 정합니다. 새 환경 변수는 `core/config.py`와 `backend/.env.example`에 추가합니다.

## 확인 방법

    cd backend
    .venv\Scripts\python -m pytest -q

`uvicorn main:app --reload` 후 http://localhost:8000/docs 에서 요청해 봅니다.