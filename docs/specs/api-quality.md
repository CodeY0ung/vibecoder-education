# API 명세: 분석 결과 형식, 관리자

공통 규칙(JSON 이름, 오류 형식, 로그인 쿠키)과 API 목록은 [api.md](api.md)에 있습니다. 이 문서는 이우영 담당입니다.

## 지도 형식: MapNode

원본은 [`frontend/lib/types/map.ts`](../../frontend/lib/types/map.ts)입니다. 예시는 `frontend/lib/data.ts`의 "모여봐"입니다.

```ts
type Evidence = { path: string; startLine: number; endLine: number };
type Side = "client" | "server" | "store";   // 화면(사용자 포함), 서버, 저장소와 외부 서비스

type MapNode = {
  id: string;
  name: string;
  tech: string;
  summary: string;
  pitch: string;                       // 면접에서 그대로 말할 수 있는 설명
  why?: { name?: string; choice: string; alternative: string; limit: string };  // name: 고른 방법의 짧은 이름(20자 이하, 예: "Serializable 트랜잭션"). 2026-12-16 추가라 옛 결과에는 없음. choice: 좋은 점 1~2문장
  pos: { x: number; y: number };       // 부모 지도 위의 위치 0~100
  children?: MapNode[];
  edges?: { from: string; to: string; label: string;
            guessed?: boolean }[];             // 코드에서 직접 호출을 확인하지 못한 연결
  flow?: boolean;                      // 하위 노드가 데이터가 거치는 단계인 기능
  segments?: { from: string; to: string; steps: string[];  // 기능에만. 데이터가 출발해 도착할 때까지
               failure: boolean;                 // 실패했을 때만 지나는 길
               fromSide?: Side; toSide?: Side }[];  // 출발한 곳과 도착한 곳이 있는 칸 (2026-12-15 추가)
  io?: { receives: string; passes: string; branches: string[];  // 단계에만
         side?: "client" | "server" };           // 단계의 코드가 있는 칸. 코드로 정한다 (2026-12-15 추가)
  architecture?: {                     // 최상위 노드에만. layer 1 화면, 2 서버, 3 저장소와 외부 서비스
    parts: { id: string; layer: number; name: string; tech: string; summary: string }[];
    links: { from: string; to: string; label: string }[];
  };
  code?: { path: string; startLine: number; source: string;
           notes: { from: number; to: number; title: string; body: string }[] };
  questions: { id: string; q: string; weak: string; strong: string; followUp?: string;
               evidence?: Evidence[]; inferred?: boolean }[];
  evidence?: Evidence[];               // summary, pitch, why의 근거 (FR-09)
  inferred?: boolean;                  // 근거 없이 추정한 설명이면 true (NFR-05)
};
```

화면이 깨지지 않으려면 분석 결과가 지켜야 하는 조건입니다.

1. 맨 위 노드의 `id`는 `root`이고, 그 `pitch`가 요약 화면의 1분 소개입니다.
2. 깊이는 세 단계까지입니다: 전체 구조(root) → 기능(`flow: true`) → 단계. 기능의 `segments.steps`가 `children`의 id를 순서대로 담고, 실패 길은 성공 길 뒤에 둡니다. `edges`는 이어지는 두 단계 사이에만 있습니다.
3. 노드 `id`는 영문 소문자, 숫자, `-`만 쓰고 형제끼리 겹치지 않습니다. 질문 `id`는 지도 전체에서 겹치지 않습니다.
4. 기능은 1~5개, 기능의 단계는 1~18개입니다. 맨 아래 노드(단계)는 `code`와 `io`를 가집니다. 같은 코드가 여러 단계에 나올 수 있습니다. root와 기능의 `pitch`는 줄바꿈이 있는 말하기용 설명이며 파일명과 함수명을 쓰지 않습니다.
5. `code.notes`는 1개 이상이고, 줄 번호는 `source` 범위 안이며 서로 겹치지 않습니다.
6. 전체 질문은 15개이며(FR-10), root와 기능에만 둡니다. root와 모든 기능에 1개 이상 있고, 단계의 `questions`는 빈 배열입니다. 질문과 `interview`는 분석 때 만들어 면접 화면(4번)이 씁니다. 지도 화면에는 질문과 준비한 질문 수를 보이지 않습니다(2026-12-15, `components/map/Questions.tsx`의 `SHOW_ON_MAP`). 만들기를 끄는 스위치는 `map_builder.py`의 `MAKE_QUESTIONS`입니다.
7. `edges`의 `from`, `to`는 같은 노드의 자식 `id`입니다.
8. `pos`는 블록이 겹치지 않게 15~85 사이에 둡니다.
9. `evidence`가 없는 설명은 `inferred: true`입니다. 근거의 파일과 줄은 실제 저장소에 있어야 합니다.

기능은 사용자가 서비스를 쓰는 순서대로 나옵니다. 화면의 첫 화면은 전체 구조, 기능 흐름, 설명 탭이고, 기능 화면은 `io.side`와 `fromSide`·`toSide`로 단계를 화면·서버·저장소 칸에 놓습니다. 값이 없는 예전 결과는 파일 경로로 짐작합니다.

## 사용 지표와 관리자 페이지 (2026-12-08 추가)

설계는 "수집 데이터, 동의, 관리자 페이지 정리"(12/06)를 따릅니다. 기본으로는 숫자만 모읍니다. 계정, 저장소 이름과 경로, 코드, 질문과 답변 원문, IP는 저장하지 않습니다. 저장하는 값은 숫자, 참/거짓, 40자 이하의 코드 문자열뿐이고 그 밖의 값은 서버가 버립니다. 원시 이벤트는 90일 뒤 날짜별 개수만 남기고 지우고, 관리자 기록은 1년 뒤 지웁니다. 저장 위치는 서버의 SQLite 파일(`METRICS_DB`, 기본 `backend/data/metrics.sqlite3`)입니다.

서버가 직접 남기는 것:

| 종류 | 값 |
| --- | --- |
| `analysis` | 성공·실패·취소, 멈춘 단계, 실패 이유 코드, 걸린 시간, 대기 시간, 파일 수 구간, 크기 구간, 기능·질문 수, 근거가 확인된 단계 수 |
| `repo_lang`, `repo_ext_other`, `repo_tag` | 언어별 파일 수와 비율, 전용 파서가 없는 확장자(상위 20개), 지도에 적힌 기술 이름 |
| `llm` | 기능 이름, effort, 토큰, 시간, 재시도 여부, 응답 상태 |
| `evaluate`, `ask` | 판정 수와 짚은 수·인용 일치 수, 답변 결과와 질문 주제(`concept`, `location`, `flow`, `interview`, `other`), 시간 |
| `login`, `limit`, `queue` | 로그인 성공·실패, 한도 초과 종류, 대기열 길이 |

### POST /api/events

화면이 보내는 이벤트입니다. 로그인 없이 보낼 수 있고 응답은 204입니다. 모르는 `kind`나 범위를 벗어난 값은 422, 한 클라이언트가 1분에 120번을 넘기면 429입니다.

```ts
type EventRequest =
  | { kind: "tour_start" | "example_open" | "pdf_export" | "result_load"; props?: {} }
  | { kind: "visit"; props: { returning: boolean } }
  | { kind: "tour_step"; props: { step: number } }
  | { kind: "tour_end"; props: { step: number; finished: boolean } }
  | { kind: "interview_done"; props: { items: number; hit: number; total: number } }
  | { kind: "interview_item"; props: { slot: number; points: number; hit: number; first: number; dontknow: boolean; fallback: boolean; follow: boolean } }
  | { kind: "feedback"; props: { target: "ask" | "evaluate"; up: boolean; reason?: "wrong" | "vague" | "hard" | "slow" | "other" } };
```

### 관리자 API

관리자만 씁니다. 로그인하지 않았으면 401, 관리자가 아니면 403, 로그인한 지 12시간이 넘었으면 401입니다. 관리자는 환경 변수 `ADMIN_USERS`와 설정의 `admins`에 적힌 사용자입니다. 설정은 `ADMIN_USERS`에 적힌 관리자만 바꿉니다(그 밖은 403). 조회, 설정 변경, 기록 추가, 내보내기는 모두 감사 로그에 남습니다.

| 경로 | 내용 |
| --- | --- |
| `GET /api/admin/summary?days=7\|30\|90` | 기간의 집계와 직전 같은 기간의 개요, 경고 문장. 형식은 `frontend/lib/types/admin.ts`의 `AdminSummary`. 표본이 5건보다 적은 세부 항목은 "5건 미만 합계"로 합쳐집니다 |
| `GET /api/admin/settings`, `PUT /api/admin/settings` | `{ values, canEdit, needsApproval, pending: { name, value, actor }[] }`. `ADMIN_USERS`에 관리자가 둘 이상이면 `PUT`은 변경을 `pending`에 올리기만 하고, 올린 사람이 아닌 관리자가 `POST /api/admin/settings/{name}/approve`를 본문 `{ value }`(화면에서 본 `pending`의 값)와 함께 불러야 반영됩니다(자기 것을 승인하거나, 기다리는 변경이 없거나, 본 값과 기다리는 값이 다르면 409). `DELETE /api/admin/settings/{name}/pending`은 올린 변경을 버립니다. 관리자가 한 명이면 바로 반영됩니다. `PUT`의 본문은 `{ name, value }`. 바꿀 수 있는 값: `running_jobs`, `queued_jobs`, `analyses_per_client_hour`, `analyses_total_hour`, `daily_cost_limit`(달러, 넘으면 LLM 호출을 멈춤), `admins` |
| `GET·POST /api/admin/notes`, `PATCH /api/admin/notes/{id}` | 관리자가 남기는 기록(제한값 조정 제안, 파서 추가 대상 등). 영역은 `limits`, `parser`, `effort`, `quality`, `interview`, `ask` |
| `GET /api/admin/audits` | 최근 100건의 `{ at, actor, action }` |
| `GET /api/admin/export.csv?days=` | 날짜와 종류별 개수 |
