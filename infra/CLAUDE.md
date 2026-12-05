# 인프라 규칙

작업 목록은 `docs/specs/infra.md`에 있다.

- 배포 설정(Dockerfile, compose, 배포 스크립트)은 `infra/`에 둔다.
- 자동 검사는 `.github/workflows/`에 있다.
- 비밀값은 파일에 쓰지 않고 배포 환경이나 GitHub Secrets에 등록한다.
- 배포는 AWS 가상 서버 한 대와 Docker Compose다. 빌드는 GitHub Actions에서 하고 서버는 실행만 한다.
