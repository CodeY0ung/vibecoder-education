# 백엔드 규칙 (클린 아키텍처)

작업 목록: `projects`·`accounts`는 `docs/specs/backend.md`, `analysis`·`interview`·`rag`는 `docs/specs/ai.md`. API 형식은 `docs/specs/api.md`.

업무 단위(BC)는 `apps/<이름>/` 하나다. 새 BC는 `apps/_template`을 복사한다. 예시는 `apps/projects`.

| 계층 | 폴더 | import 가능 |
| --- | --- | --- |
| domain | `domain/` | 표준 라이브러리, 같은 BC의 domain |
| app | `app/` | 표준 라이브러리, pydantic, 같은 BC의 domain·app |
| inbound | `adapter/inbound/` | 같은 BC의 domain·app·inbound·dependencies, core, 외부 라이브러리 |
| outbound | `adapter/outbound/` | 같은 BC의 domain·app·outbound, core, 웹 프레임워크가 아닌 외부 라이브러리 |
| dependencies | `dependencies/` | 같은 BC의 domain·app·outbound, core, 외부 라이브러리 |

- BC끼리는 서로 import하지 않는다. 데이터는 ID나 API 응답으로 주고받는다.
- 외부 의존(DB, LLM, GitHub)은 `app/ports/output.py`에 추상 클래스로 정의하고 `adapter/outbound`에서 구현한다.
- 라우터는 `main.py`가 `apps/<BC>/adapter/inbound/api.py`의 `router`를 찾아 자동으로 등록한다. 새 BC를 만들어도 `main.py`는 고치지 않는다. `_`로 시작하는 폴더는 등록하지 않는다.
- 요청·응답 스키마는 `core/schema.py`의 `ApiModel`을 상속한다(JSON은 camelCase).
- 환경 변수는 `core/config.py`와 `core/settings/`에서만 읽는다. 새 값은 `core/settings/`의 자기 파일(`input.py` 정보남, `admin.py` 이우영, `db.py` 박소연, `common.py` 공통)에 추가한다. 면접에 설정이 필요해지면 `interview.py`를 만들고 `core/config.py`의 `Settings`에 더한다.
- 끝내기 전에 `pytest`를 통과시킨다. 계층 검사는 `tests/architecture`에 있다.
- 테스트는 사람별 폴더에 둔다: `tests/input`(정보남), `tests/quality`(이우영), `tests/rag`(박소연), `tests/interview`(윤성혜), `tests/common`(공통).
