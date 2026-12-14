# API 명세: 질문 도우미

공통 규칙(JSON 이름, 오류 형식, 로그인 쿠키)과 API 목록은 [api.md](api.md)에 있습니다. 이 문서는 박소연 담당입니다.

## POST /api/ask (FR-14, FR-16, NFR-05)

서버가 코드를 보관하지 않으므로 프론트가 질문과 함께 관련 코드를 보냅니다.

```ts
type AskRequest = {
  question: string;
  path: string[];                      // 지금 보는 노드
  note: { from: number; to: number; title: string; body: string } | null;  // 선택한 줄 해설
  sources: { path: string; startLine: number; source: string }[];
  allowGuess: boolean;                 // 처음에는 false
  candidates: { questionId: string; q: string }[];  // 지도에 준비된 질문. 없으면 []
};

type AskResponse = {
  status: "matched" | "answered" | "guess" | "noEvidence";
  answer: Answer | null;               // matched와 noEvidence면 null
  matchedQuestionId: string | null;    // matched일 때만
};
```

`Answer`는 [`frontend/lib/answers.ts`](../../frontend/lib/answers.ts)의 형식이며, 각 `step`에 `evidence?: Evidence[]`를 더합니다.

`matched`는 `candidates` 중 뜻이 같은 질문을 찾은 경우로, 화면은 그 질문의 준비된 답변을 보여 줍니다. 서버가 임베딩을 쓰지 않으면 `matched`는 나오지 않습니다([ai.md](ai.md)의 A8).

각 `step`의 `path`는 요청의 `path` 그대로입니다. `lines`는 근거가 `sources`의 첫 번째 코드(지금 보는 코드)에 있을 때만 주고, 다른 코드의 근거는 `evidence`에만 담습니다.

근거를 못 찾으면 `noEvidence`를 돌려줍니다. 화면은 "답할 수 없다"고 알리고, 사용자가 원하면 `allowGuess: true`로 다시 보내 `guess`를 받아 "추정"으로 표시합니다.
