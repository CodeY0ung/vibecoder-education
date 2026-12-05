# 백엔드 규칙 (클린 아키텍처)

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
- 라우터는 `main.py`에 `include_router`로 등록한다.
- 환경 변수는 `core/config.py`에서만 읽는다.
- 끝내기 전에 `pytest`를 통과시킨다. 계층 검사는 `tests/architecture`에 있다.
