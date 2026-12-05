# API 명세

프론트(Next.js)와 백엔드(FastAPI)가 주고받는 형식의 기준입니다. 실행 중인 서버의 `/docs`는 구현된 것만 보여 주며, 계획은 이 문서가 기준입니다.

## 공통

- 기본 주소: 프론트의 `NEXT_PUBLIC_API_BASE` (로컬 `http://localhost:8000`)
- JSON 필드 이름은 **camelCase**입니다. 백엔드 스키마는 `core/schema.py`의 `ApiModel`을 상속합니다(파이썬 코드에서는 snake_case).
- 오류 응답은 `{ "detail": "사용자에게 보여 줄 한국어 문장" }`입니다. 필수 필드 누락처럼 FastAPI가 만드는 422는 `detail`이 배열입니다.
- 1차에는 로그인이 없습니다.

## 목록

| 메서드와 경로 | 담당 | BC | 단계 | 상태 |
| --- | --- | --- | --- | --- |
| `GET /health` | 공통 | - | 1차 | 구현됨 |
| `POST /api/projects` | 백엔드 | `projects` | 1차 | 형식 검증만 구현 |
| `POST /api/analyses` | AI | `analysis` | 1차 | 예정 |
| `GET /api/analyses/{id}` | AI | `analysis` | 1차 | 예정 |
| `POST /api/ask` | AI | `rag` | 1차 여유 시 | 예정 |
| `POST /api/interview/evaluate` | AI | `interview` | 2차 | 초안 |
| 계정·운영 | 백엔드 | `accounts` | 2차 | 초안 |

## 흐름

    프론트 → POST /api/projects      주소 형식과 저장소 존재 확인
    프론트 → POST /api/analyses      분석 시작, id 받음
    프론트 → GET  /api/analyses/{id} 2초마다 조회, done이면 결과를 브라우저에 저장

## POST /api/projects (FR-01, FR-02)

요청 `{ "sourceUrl": "https://github.com/owner/repo" }`

성공 201 `{ "id": "문자열", "sourceUrl": "https://github.com/owner/repo" }`

| 상태 | 경우 |
| --- | --- |
| 422 | GitHub 저장소 주소 형식이 아님 |
| 404 | 저장소가 없거나 접근할 수 없음 (예정) |
| 502 | GitHub 확인에 실패 (예정) |

`sourceUrl`은 `https://`로 시작해야 합니다. 화면에서 `github.com/...`만 입력하면 프론트가 `https://`를 붙입니다.

## POST /api/analyses (FR-03, FR-08)

요청 `{ "sourceUrl": "https://github.com/owner/repo" }`

성공 202 `AnalysisJob`

| 상태 | 경우 |
| --- | --- |
| 422 | 주소 형식 오류 |
| 404 | 저장소가 없거나 비공개 |
| 413 | 저장소가 크기 한도를 넘음 |
| 429 | 요청 한도 초과 |

## GET /api/analyses/{id}

성공 200 `AnalysisJob`. 404는 서버가 모르는 id입니다(재시작 등). 프론트는 분석을 다시 요청하도록 안내합니다.

```ts
type AnalysisJob = {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  /** 0 파일 구조 읽는 중, 1 큰 영역으로 나누는 중, 2 영역 사이의 연결 찾는 중, 3 면접 질문 만드는 중 */
  step: 0 | 1 | 2 | 3;
  /** failed일 때만 */
  error: string | null;
  /** done일 때만 */
  result: Analysis | null;
};

type Analysis = {
  sourceUrl: string;
  map: MapNode;
  interview: InterviewItem[];
};
```

## 지도 형식: MapNode

원본은 [`frontend/lib/types.ts`](../../frontend/lib/types.ts)입니다. 예시는 `frontend/lib/data.ts`의 "모여봐"입니다.

```ts
type Evidence = { path: string; startLine: number; endLine: number };

type MapNode = {
  id: string;
  name: string;
  tech: string;
  summary: string;
  pitch: string;                       // 면접에서 그대로 말할 수 있는 설명
  why?: { choice: string; alternative: string; limit: string };
  pos: { x: number; y: number };       // 부모 지도 위의 위치 0~100
  children?: MapNode[];
  edges?: { from: string; to: string; label: string }[];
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
2. 깊이는 세 단계까지입니다: 전체 구조(root) → 영역 → 기능.
3. 노드 `id`는 영문 소문자, 숫자, `-`만 쓰고 형제끼리 겹치지 않습니다. 질문 `id`는 지도 전체에서 겹치지 않습니다.
4. 중간 노드는 `children`(2~6개 권장), 맨 아래 노드는 `code`를 가집니다.
5. `code.notes`는 1개 이상이고, 줄 번호는 `source` 범위 안이며 서로 겹치지 않습니다.
6. 모든 노드에 질문이 1개 이상 있고, 전체 질문은 15개입니다(FR-10).
7. `edges`의 `from`, `to`는 같은 노드의 자식 `id`입니다.
8. `pos`는 블록이 겹치지 않게 15~85 사이에 둡니다.
9. `evidence`가 없는 설명은 `inferred: true`입니다. 근거의 파일과 줄은 실제 저장소에 있어야 합니다.

## 면접 형식: InterviewItem (FR-17, FR-18)

```ts
type InterviewItem = {
  questionId: string;                  // 지도 안의 질문 id
  path: string[];                      // 그 질문이 있는 노드까지의 id (root 제외)
  points: {
    label: string;                     // 짚어야 하는 핵심
    why: string;                       // 왜 필요한지
    follow: string;                    // 빠졌을 때의 꼬리 질문
    keywords: string[];                // 소문자, 공백 없음. 하나라도 답변에 있으면 짚음
  }[];
};
```

항목은 6개, 항목마다 `points`는 2~3개입니다. 1차 판정은 프론트가 합니다(답변에서 공백을 없애고 소문자로 바꾼 뒤 `keywords` 포함 여부).

## POST /api/ask (FR-14, FR-16, NFR-05)

서버가 코드를 보관하지 않으므로 프론트가 질문과 함께 관련 코드를 보냅니다.

```ts
type AskRequest = {
  question: string;
  path: string[];                      // 지금 보는 노드
  note: { from: number; to: number; title: string; body: string } | null;  // 선택한 줄 해설
  sources: { path: string; startLine: number; source: string }[];
  allowGuess: boolean;                 // 처음에는 false
};

type AskResponse = {
  status: "answered" | "guess" | "noEvidence";
  answer: Answer | null;               // noEvidence면 null
};
```

`Answer`는 [`frontend/lib/answers.ts`](../../frontend/lib/answers.ts)의 형식이며, 각 `step`에 `evidence?: Evidence[]`를 더합니다.

근거를 못 찾으면 `noEvidence`를 돌려줍니다. 화면은 "답할 수 없다"고 알리고, 사용자가 원하면 `allowGuess: true`로 다시 보내 `guess`를 받아 "추정"으로 표시합니다.

## POST /api/interview/evaluate (FR-19, 2차 초안)

```ts
type EvaluateRequest = {
  question: string;
  points: { label: string; why: string }[];
  answer: string;
  sources: { path: string; startLine: number; source: string }[];
};

type EvaluateResponse = {
  results: { hit: boolean; reason: string; evidence: Evidence[] }[];  // points와 같은 순서
  followUp: string | null;
};
```

## 계정·운영 (FR-22, FR-25~29, 2차 초안)

단계가 정해지면 백엔드 담당이 상세화합니다.

| 메서드와 경로 | 내용 |
| --- | --- |
| `GET /api/auth/{provider}/login`, `GET /api/auth/{provider}/callback` | 소셜 로그인, 첫 로그인 시 가입 (FR-25, FR-26) |
| `POST /api/auth/logout` | 로그아웃 |
| `GET /api/me`, `DELETE /api/me` | 내 정보, 탈퇴 (FR-27) |
| `POST /api/bug-reports` | 버그 제보 (FR-28) |

내보내기(FR-29)는 파일 형식이 정해지지 않았습니다. 데이터가 브라우저에 있으므로 프론트에서 만드는 것을 우선 검토합니다.
