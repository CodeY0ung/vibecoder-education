# analysis 폴더의 파일별 담당

이 폴더는 여러 기능이 함께 쓴다. 자기 기능의 파일만 고치고, 다른 기능의 파일이나 공통 파일을 바꿔야 하면 담당자에게 알린다. 기능 번호와 담당자는 저장소 루트의 `CLAUDE.md`에 있다.

| 기능 | 파일 |
| --- | --- |
| 1. 분석 입력·속도 | `adapter/inbound/api.py`, `adapter/inbound/schemas.py`, `adapter/inbound/upload.py`, `adapter/outbound/github_source.py`, `adapter/outbound/zip_extractor.py`, `adapter/outbound/temp_workspace.py`, `adapter/outbound/core_recorder.py`, `adapter/outbound/anthropic_llm.py`, `adapter/outbound/claude_cli_llm.py`, `app/job_service.py`, `app/llm_gateway.py`, `domain/job.py`, `domain/files.py`, `domain/limits.py`, `domain/rate_limit.py` |
| 2. 분석 품질 | `adapter/inbound/map_schemas.py`, `adapter/inbound/schemas_base.py`, `adapter/outbound/tree_sitter_parser.py`, `adapter/outbound/language_pack_parser.py`, `app/map_builder.py`, `app/map_prompts.py`, `app/outline_builder.py`, `domain/map.py`, `domain/evidence.py`, `domain/candidates.py`, `domain/languages.py`, `domain/links.py`, `domain/outline.py`, `domain/references.py`, `domain/structure.py` |
| 4. 면접 | `adapter/inbound/question_schemas.py`, `app/question_builder.py`, `app/question_prompts.py`, `domain/questions.py` |
| 공통 | `app/ports/output.py`, `domain/llm.py`, `domain/errors.py`, `dependencies/__init__.py` |

- 결과 형식(`domain/map.py`, `map_schemas.py`)은 2번이 정한다. 질문 형식(`domain/questions.py`, `question_schemas.py`)은 4번이 정한다. 둘 다 `docs/specs/api.md`를 따른다.
- 새 파일을 만들면 이 표에 담당을 적는다.
