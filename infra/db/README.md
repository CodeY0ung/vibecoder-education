# DB 설정 (박소연)

배포(Docker Compose)에 DB를 붙이는 방법입니다. compose 파일은 배포 담당(윤성혜)이 만들고, 아래 내용을 그 안에 넣습니다. 서비스 이름과 컨테이너 안 경로는 compose에 맞게 바꿉니다.

## DB 파일

DB는 따로 서버를 두지 않는 SQLite 파일입니다. 백엔드 프로세스 1개가 직접 읽고 씁니다(infra.md).

| 파일 | 내용 | 코드 |
| --- | --- | --- |
| `backend/data/app.sqlite3` | 회원, 세션, GitHub 토큰(암호화) | `backend/core/store/` |
| `backend/data/metrics.sqlite3` | 사용 지표, 동의 기록, 관리자 설정 | `backend/core/metrics.py` |

**컨테이너를 새로 만들면 안의 파일은 지워집니다.** 그래서 `backend/data` 폴더를 볼륨에 연결해야 합니다. 안 하면 배포할 때마다 모두 로그아웃되고 지표가 사라집니다.

## compose에 넣을 것

```yaml
services:
  backend:
    # ...이미지, 포트 등은 배포 설정대로
    environment:
      TOKEN_ENCRYPTION_KEY: ${TOKEN_ENCRYPTION_KEY}   # 서버의 .env에서 읽는다. 파일에 값을 쓰지 않는다
    volumes:
      - vibeon-data:/app/backend/data                 # 컨테이너 안 backend/data 경로에 맞춘다

  db-backup:                                          # 평소에는 뜨지 않고, 백업할 때만 실행한다
    image: python:3.12-slim
    profiles: ["tools"]
    volumes:
      - vibeon-data:/data
      - ./backups:/backups
      - ./infra/db/backup.py:/backup.py:ro
    command: ["python", "/backup.py", "--source", "/data", "--dest", "/backups", "--keep", "14"]

volumes:
  vibeon-data:
```

- `DATABASE_URL`은 비워 두면 `backend/data/app.sqlite3`를 씁니다. 다른 경로를 쓰려면 `sqlite:///경로`로 넣습니다.
- 백업 폴더(`./backups`)도 소유자만 읽게 둡니다. 스크립트가 폴더는 0700, 파일은 0600으로 만듭니다.

## 서버 환경 변수

| 이름 | 내용 |
| --- | --- |
| `TOKEN_ENCRYPTION_KEY` | GitHub 토큰 암호화 키. **비어 있으면 서버를 켤 때마다 임시 키를 써서, 다시 켜면 저장한 토큰을 읽지 못합니다.** 한 번 만들어 서버 `.env`나 GitHub Secrets에만 넣습니다. 키를 바꾸면 저장된 토큰은 읽지 못하고, 사용자는 GitHub을 다시 연결해야 합니다. |

키 만들기 (한 번만):

    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

## 백업

하루 한 번, 서버의 cron으로 실행합니다. 백업 스크립트(`backup.py`)는 서버가 DB를 쓰는 중에도 깨지지 않게 SQLite 백업 기능으로 복사하고, 무결성을 검사하고, 파일마다 최근 14개만 남깁니다.

    # 서버에서 crontab -e, 매일 새벽 4시(서버 시각)
    0 4 * * * cd /srv/vibeon && docker compose run --rm db-backup >> backups/backup.log 2>&1

- `/srv/vibeon`은 compose 파일이 있는 폴더로 바꿉니다.
- 백업에는 사용자 코드가 없습니다. 토큰은 암호화된 채로만 들어갑니다. 동의받은 질문·답변 원문(1년 보관)은 `metrics.sqlite3`에 들어 있으므로 백업도 서버 밖으로 함부로 옮기지 않습니다.
- 서버 디스크가 통째로 망가지는 경우까지 대비하려면 백업 폴더를 서버 밖(S3 등)에도 복사해야 합니다. 이 부분은 배포 담당과 함께 정합니다.

## 되돌리기

1. 백엔드를 멈춥니다: `docker compose stop backend`
2. 백업본을 볼륨의 원래 이름으로 복사합니다. 예: `backups/app-20261215-040000.sqlite3` → 볼륨의 `app.sqlite3`
3. 백엔드를 켭니다: `docker compose start backend`

되돌리면 백업 이후에 생긴 로그인은 사라져서, 그 사람들은 다시 로그인하면 됩니다.

## 확인

- 배포한 뒤 백엔드를 한 번 다시 시작해도 로그인이 유지되면 볼륨이 붙은 것입니다(로그인 코드가 창구를 쓰게 된 뒤).
- `docker compose run --rm db-backup`을 직접 한 번 실행해 `backups/`에 파일이 생기는지 봅니다.
- 테스트: `backend`에서 `python -m pytest tests/rag/test_db_backup.py tests/rag/test_store.py`
