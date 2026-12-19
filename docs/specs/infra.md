# 기능 명세: 배포 (윤성혜, `6y666-sh`), DB (박소연)

먼저 읽기: [README.md](README.md), [api.md](api.md), [`infra/CLAUDE.md`](../../infra/CLAUDE.md). 배포(`infra/`, `.github/`)는 윤성혜(`feat/interview`), DB(I5와 `infra/`의 DB 설정)는 박소연(`feat/rag`) 담당입니다.

## 목표

2026-12-11에 누구나 접속할 수 있는 주소로 바이브온을 배포합니다.

## 지금 상태

GitHub Actions의 `build` 검사(프론트 빌드, 백엔드 테스트)만 있습니다. 배포 설정, Docker, DB는 없습니다. 1차에 로그인이 들어가므로 DB가 필요합니다.

## 구성

    사용자 ── HTTPS ──> AWS 가상 서버 한 대 (Docker Compose)
                          ├─ 프록시: 도메인, 인증서. /api 는 백엔드, 나머지는 프론트
                          ├─ 프론트 (Next.js)
                          ├─ 백엔드 (FastAPI, 분석 작업 포함, 프로세스 1개)
                          └─ DB, 작업 임시 폴더(디스크)

- Lightsail(월 고정 요금, 단순)과 EC2 중 인프라 담당이 고릅니다. 가격은 공식 페이지에서 확인하고, 다 쓴 서버는 삭제합니다.
- 메모리 2GB로 시작하고 샘플 저장소를 분석해 보며 조정합니다(추정값). 2GB 요금제의 가격을 따로 확인합니다.
- **빌드는 서버에서 하지 않습니다.** GitHub Actions에서 이미지를 만들어 저장소(예: GitHub Container Registry)에 올리고, 서버는 받아서 실행만 합니다.
- 프론트와 백엔드를 한 도메인으로 묶으면 로그인 쿠키와 CORS 문제가 줄어듭니다.

## 1차 작업 (순서대로)

- [ ] **I1. 서버와 도메인** (12/07): 요금제 결정, 도메인, HTTPS 인증서. DB 종류는 박소연과 정합니다.
- [ ] **I2. 빈 상태 먼저 배포**: 지금 `main`의 화면과 백엔드 `/health`를 Docker Compose로 올립니다.
  - 완료: `https://` 주소에서 화면이 열리고 백엔드 호출이 됩니다.
- [ ] **I3. 환경 변수와 비밀값**

  | 이름 | 위치 | 내용 |
  | --- | --- | --- |
  | `NEXT_PUBLIC_API_BASE` | 프론트 (빌드 시점) | 백엔드 주소. 브라우저에 공개되므로 비밀값 금지 |
  | `FRONTEND_BASE_URL` | 백엔드 | 허용할 프론트 주소 (CORS) |
  | `LLM_API_KEY` | 백엔드 비밀값 | LLM 키 |
  | `LLM_MODEL` | 백엔드 | 모델 이름 |
  | `GITHUB_TOKEN` | 백엔드 비밀값, 선택 | GitHub API 호출 한도 완화 |
  | `DATABASE_URL` | 백엔드 비밀값 | 계정 DB |
  | `SESSION_SECRET` | 백엔드 비밀값 | 세션 서명·암호화 |
  | `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` | 백엔드 비밀값 | GitHub 로그인 |
  | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | 백엔드 비밀값 | Google 로그인 |
  | `KAKAO_CLIENT_ID`, `KAKAO_CLIENT_SECRET` | 백엔드 비밀값 | 카카오 로그인 |

- [ ] **I4. 로그인 준비** (백엔드와 함께, 12/07 시작): GitHub·Google·카카오에 OAuth 앱을 등록하고 로컬과 배포의 콜백 주소를 넣습니다. 외부 서비스의 설정과 심사에 시간이 걸릴 수 있어 먼저 합니다.
- [ ] **I5. DB** [박소연]: 생성, 연결, 백업. 2GB 서버에서 함께 돌릴 수 있는지 확인합니다.
  - 된 것(12/15): DB는 SQLite 파일(`backend/data/app.sqlite3`). 로그인 저장 창구 `backend/core/store/`(회원, 세션 해시, GitHub 토큰 암호화, 파일 0600). 백업 스크립트 `infra/db/backup.py`와 compose에 넣을 볼륨·환경 변수·백업 설정은 [`infra/db/README.md`](../../infra/db/README.md).
  - 된 것(12/16): `core/auth.py`가 창구로 회원·세션·토큰을 저장(정보남, [backend.md](backend.md)의 B2). 테스트는 메모리 DB. 남은 것: compose에 볼륨·`TOKEN_ENCRYPTION_KEY`·백업 cron 붙이기(배포 설정이 생긴 뒤 윤성혜와), 배포 서버에서 확인.
- [ ] **I6. 자동 배포**: `main`에 합치면 이미지를 만들고 서버에 반영합니다.
- [ ] **I7. 비용 통제**: LLM API의 월 사용 한도를 설정하고 서버 요금을 팀에 공유합니다.
- [ ] **I8. 삭제 검증**: 성공, 오류, 시간 초과, 강제 종료 후 재시작에서 작업 폴더가 비워지는지 배포 환경에서 확인합니다(구현은 AI).
- [ ] **I9. 운영 확인**: 로그를 보는 방법과 되돌리는 방법을 `infra/README.md`에 적습니다.

## 지켜야 할 조건

- 반드시 **HTTPS**입니다. 마이크(음성 인식)는 보안 연결에서만 동작합니다.
- 분석 작업 상태를 메모리에 두므로 백엔드는 **프로세스 1개**로 실행합니다. 재시작하면 진행 중인 분석은 사라집니다.
- 작업 임시 폴더는 Docker의 지정한 경로 하나에 모읍니다. 2GB 서버에서는 메모리를 쓰는 tmpfs 대신 디스크를 씁니다.
- 디스크는 동시 분석과 대기 파일을 합쳐 약 1GB(추정)에 Docker 이미지와 DB를 더해 잡습니다.
- 서버에 사용자 코드를 영구 저장하지 않습니다(FR-23). 코드가 로그와 백업에 남지 않게 합니다.
- 프록시의 업로드 허용 크기를 zip 한도(30MB)에 맞춥니다.
- LLM은 처음에 API를 씁니다. GPU와 온프레미스 모델 서버를 두지 않습니다([LLM 사용 방침](README.md#llm-사용-방침)).
- Python 3.12, Node.js 22.
- `.github/workflows/ci.yml`의 작업 이름 `build`는 `main` 병합의 필수 검사라 바꾸지 않습니다.
- 공개 저장소이므로 키와 서버 접속 정보를 커밋하지 않습니다.

## 2차

사용량 모니터링(NFR-07), 작업 하나씩 온프레미스 LLM으로 교체(FR-24)

## 다른 담당과의 접점

- AI·백엔드: 새 환경 변수와 필요한 자원을 전달받습니다.
- 전원: 배포 주소를 공유합니다.

## 확인 방법

- PR의 `build` 검사가 통과합니다.
- 배포 주소에서 `/health`가 `{"status":"ok"}`이고, 시작 → 지도 → 면접관 모드가 열립니다.