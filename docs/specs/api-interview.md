# API 명세: 면접

공통 규칙(JSON 이름, 오류 형식, 로그인 쿠키)과 API 목록은 [api.md](api.md)에 있습니다. 이 문서는 윤성혜 담당입니다.

## 로그인 (2026-12-15)

`evaluate`, `intro`, `polish`, `compare`는 LLM 비용이 들어 로그인한 사람만 씁니다. 로그인 쿠키가 없으면 모델을 부르지 않고 401(`detail`: "로그인한 뒤에 쓸 수 있습니다.")을 돌려줍니다. 손님은 예시 프로젝트만 쓰고, 예시 프로젝트는 이 API를 부르지 않습니다(판정은 `keywords`, 소개·비교는 미리 적은 예시). 내 프로젝트인데 로그인하지 않았으면 화면은 시작·만들기·다듬기 버튼 대신 로그인 안내를 보입니다.

## 질문의 난이도

지도의 질문(`MapNode.questions`, [api-quality.md](api-quality.md))에 선택 필드 하나가 더해집니다. 질문 형식은 4번이 정합니다.

```ts
level?: 1 | 2 | 3;                     // 1 기본(무엇을 어떻게), 2 심화(왜, 다른 방법), 3 압박(실패, 동시성, 규모, 보안, 한계)
```

- 새 분석 결과와 예시 프로젝트는 모든 질문에 `level`이 있습니다. 이전 결과에는 없을 수 있고, 화면은 없으면 2로 봅니다.
- 면접 항목은 심화(2)와 압박(3) 질문에서 먼저 고릅니다. 면접관 모드는 [면접 질문] 목록 전체에서 난이도를 섞어 고르고 쉬운 질문부터 묻습니다. 같은 난이도 안에서는 섞고, 이 브라우저에서 최근에 나온 질문은 뒤로 미룹니다(localStorage `vibeon-asked:*`).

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

항목은 6개, 항목마다 `points`는 2~3개입니다. 실제 분석 결과의 판정은 [`POST /api/interview/evaluate`](#post-apiinterviewevaluate-fr-19)가 합니다. `keywords`는 예시 프로젝트와, 판정 요청이 실패했을 때 프론트가 쓰는 대체 판정용입니다(답변에서 공백을 없애고 소문자로 바꾼 뒤 포함 여부).

## POST /api/interview/evaluate (FR-19)

```ts
type EvaluateRequest = {
  question: string;
  points: { label: string; why: string }[];
  answer: string;
  sources: { path: string; startLine: number; source: string }[];
};

type EvaluateResponse = {
  results: {                           // points와 같은 순서
    verdict: "used" | "mentioned" | "notUsed";
    hit: boolean;                      // verdict가 used일 때만 true
    quote: string | null;              // 판정의 근거가 된 답변 속 문장. 답변에 없으면 null
    reason: string;
    evidence: Evidence[];
  }[];
  followUp: string | null;
};
```

- `used`는 그 핵심을 실제로 했거나 설명함, `mentioned`는 단어만 언급함, `notUsed`는 안 했다고 말했거나 다루지 않음입니다.
- `quote`는 서버 코드가 답변에 실제로 있는지 확인합니다. 확인되지 않으면 `hit`는 false입니다.
- 인용문이 그 핵심을 하지 않았다거나 모른다고 말하면 서버 코드가 `used`를 `notUsed`로 바꿉니다. 코드가 판정을 바꾸면 `reason`도 그 까닭으로 바뀝니다.
- `reason`은 판정의 이유이고, 짚지 못한 핵심이면 무엇을 더 말해야 하는지를 담습니다. 화면은 `reason`, `quote`, `evidence`를 함께 보여 줍니다.
- `followUp`은 짚지 못한 핵심을 묻는 질문일 때 있습니다. 핵심을 모두 짚었어도 방법 없이 했다고만 말한 핵심(예: "캐시를 썼습니다")이 있으면 어떻게 했는지 묻는 질문이 옵니다(짚음은 그대로). `null`이면 화면은 빠진 핵심의 `follow`를 씁니다.
- 서버는 답변을 저장하거나 로그에 남기지 않습니다.
- 요청 한도를 넘으면 429, LLM 호출에 실패하면 502입니다. 프론트는 오류이거나 15초 안에 응답이 없으면 `keywords` 판정으로 이어 갑니다.

## POST /api/interview/intro: 면접 준비의 1분·3분 소개

면접 준비 화면에서 "1분·3분 소개 만들기"를 누를 때 부릅니다. 분석 과정과는 따로 돌아갑니다.

```ts
type IntroPart = {
  name: string;
  tech: string;
  summary: string;
  pitch?: string;
  why?: { choice: string; alternative: string; limit: string } | null;
};

type IntroRequest = {
  project: IntroPart;                  // 지도의 root
  features: IntroPart[];               // root의 children, 10개까지
  role: string;                        // 사용자가 적은 본인 역할, 300자까지. 없으면 ""
  story?: string;                      // 사용자가 적은 어려웠던 문제와 해결 과정, 1000자까지. 없으면 ""
};

type IntroLine = {
  text: string;                        // 문장 하나
  purpose: string;                     // 면접에서 이 문장이 왜 필요한지
  sources: string[];                   // 화면에 보일 출처: "프로젝트 전체", '기능 "이름"', "내가 적은 역할", "내가 적은 문제·해결"
  traced: boolean;                     // 모델이 적은 출처가 모두 보낸 자료에 있고 하나 이상인지
};

type IntroResponse = {
  oneMinute: IntroLine[];              // 공백 포함 약 300자, 12문장까지
  threeMinute: IntroLine[];            // oneMinute로 시작하고 약 900자
  toConfirm: string[];                 // 근거가 없어 본인이 직접 채워야 하는 부분
};
```

- 화면은 [1분 소개] [3분 소개] 버튼으로 하나씩 보여 주고, 문장에 마우스를 올리거나 초점을 주면 `purpose`와 `sources`를 글자 위에 뜨는 말풍선으로 보여 줍니다. `traced`가 false인 문장은 "출처 확인 안 됨"으로 표시합니다.
- `story`가 있으면 3분 소개의 "어려웠던 문제와 해결" 부분을 그것으로 쓰고 1분 소개에 한 문장으로 언급합니다. 적힌 것 밖의 수치나 성과는 보태지 않습니다. 비어 있으면 그 자리는 "(확인 필요)"입니다. 1000자를 넘으면 413입니다.
- 모델은 출처를 기능 이름, "전체", "역할", "문제"로 적고, 서버는 보낸 이름에 있는 것만 남겨 화면에 보일 글로 바꿉니다.
- 소개를 만들기 전에는 화면이 분석 결과(설명, 기능 목록, 하는 일, 선택·대안·한계)를 이어 붙여 "예시" 소개를 만들어 보여 줍니다. 서버를 부르지 않습니다.

- 코드는 보내지 않고 분석 결과의 설명만 보냅니다. 서버는 받은 설명과 역할, 만든 소개를 저장하거나 로그에 남기지 않습니다.
- 분석 결과에 없는 기능, 수치, 성과, 만든 이유는 지어내지 않고 "(확인 필요)"로 남기며 `toConfirm`에 적습니다. 역할이 비어 있으면 역할도 "(확인 필요)"입니다.
- 3분 소개는 서버 코드가 1분 소개 뒤에 모델이 쓴 뒷부분을 이어 붙여 만듭니다. 그래서 1분 소개가 늘 3분 소개의 앞부분입니다.
- 설명이 1만 2천 자를 넘거나 역할이 300자를 넘으면 413, 같은 주소에서 10분에 20번을 넘으면 429, LLM 호출에 실패하면 502입니다. 화면은 45초를 기다립니다.

## POST /api/interview/polish: 역할, 문제와 해결 과정 다듬기

면접 준비의 "내가 맡은 역할"이나 "어려웠던 문제와 해결 과정" 칸에서 "AI로 다듬기"를 누를 때 부릅니다.

```ts
type PolishRequest = {
  field: "role" | "story";             // 내가 맡은 역할(300자까지), 어려웠던 문제와 해결 과정(1000자까지)
  text: string;                        // 사용자가 적은 글, 비어 있으면 422
};

type PolishResponse = {
  text: string;                        // 면접에서 말할 수 있게 다듬은 글. 칸의 글자 수 한도 안
  missing: string[];                   // 면접에서 물을 만한데 적지 않은 부분, 5개까지
};
```

- 적힌 사실만 다듬고, 적지 않은 사실·수치·성과는 보태지 않습니다. 빠진 부분은 글에 넣지 않고 `missing`으로만 알립니다.
- 다듬은 글에 원래 글에 없던 숫자가 생기거나 칸 한도를 넘으면 서버가 한 번 더 시도하고, 그래도 그러면 502입니다.
- 받은 글은 저장하거나 로그에 남기지 않습니다. 같은 주소에서 10분에 30번을 넘으면 429, 한도를 넘는 글은 413입니다.
- 화면은 다듬은 글을 같은 칸에 넣어 바로 고칠 수 있게 하고, "되돌리기"로 다듬기 전 글로 돌아갑니다. 역할과 문제·해결은 "저장"을 눌러야 이 브라우저에 저장되고(서버에는 저장하지 않음), 소개 만들기는 저장한 내용으로만 합니다.
- 예시 프로젝트에서는 두 칸에 회색 예시 글을 보여 주고, 저장한 글이 없으면 예시 소개에만 그 예시 글을 넣습니다(출처 "예시 프로젝트의 예시 글").

## POST /api/interview/compare: 선택 이유의 다른 방법 비교

면접 준비 [선택 이유] 카드의 "② 다른 방법은요?"에서 다른 방법 하나에 처음 마우스를 올릴 때, 그 카드의 다른 방법 전부를 한 번에 비교합니다.

```ts
type CompareRequest = {
  name: string;                        // 기능 이름
  summary: string;                     // 이 기능이 하는 일
  choice: string;                      // 고른 방법(why.choice)
  reason: string;                      // 고른 이유(pitch), 없으면 ""
  alternatives: string[];              // 화면에서 why.alternative를 나눈 것(문장 하나로 적혀 있으면 나누지 않고 통째로 1개). 1~5개, 비면 422, 6개 이상은 413
  limit: string;                       // why.limit
};

type CompareResponse = {
  comparisons: {
    alternative: string;               // 보낸 다른 방법 그대로, 보낸 순서
    whyMine: string;                   // 이 방법보다 내가 고른 방법이 나은 이유
    whenBetter: string;                // 이 방법이 더 나을 때
  }[];
};
```

- 화면은 `why.alternative`를 쉼표와 "또는"으로 나눕니다. 괄호 안의 쉼표(예: "Express, Spring 등")는 나누지 않습니다.
- 코드는 보내지 않습니다. 비교는 카드 설명과 일반 기술 지식으로 쓰고, 말풍선 맨 아래에 "내 코드에서 직접 확인한 내용은 아니고 일반 기술 지식에 근거함"을 작은 회색 글씨로 붙입니다.
- 카드에 없는 숫자가 생기거나 칸이 300자를 넘으면 서버가 한 번 더 시도하고, 그래도 그러면 502입니다. 개수가 다르거나 칸이 비어도 502입니다.
- 받은 글은 저장하거나 로그에 남기지 않습니다. 같은 주소에서 10분에 30번을 넘으면 429, 보낸 설명이 3000자를 넘으면 413입니다.
- 화면은 받은 비교를 이 브라우저에 저장해(`vibeon-compare:*`) 같은 카드는 다시 부르지 않습니다. 실패하면 말풍선에 이유를 보이고, 다시 마우스를 올리면 다시 시도합니다.
- 예시 프로젝트는 서버를 부르지 않고 미리 적어 둔 비교를 보여 줍니다.

## PDF 내보내기와 불러오기 (FR-29): 브라우저에서 처리

서버 API가 없습니다. PDF에 담는 형식은 다음과 같고, `Analysis`를 바꾸면 이 형식에 영향이 있습니다.

```ts
type ProjectArchive = {
  version: 1;
  analysis: Analysis;
  known: string[];                     // 준비됨으로 표시한 질문 id
  saved?: {                            // 이 브라우저에만 있던 내 글과 AI 결과. 다시 열 때 API를 부르지 않게 함께 담는다
    notes?: { role: string; story: string };          // 소개에 쓴 역할, 어려웠던 문제와 해결 과정
    compare?: Record<string, Comparison[]>;           // 기능 id → [선택 이유] 다른 방법 비교
    points?: Record<string, MadePoint[]>;             // 질문 id → POST /api/interview/points로 만든 채점 기준
    notebook?: Note[];                                // 오답노트(내 답변 포함). 저장 창에서 골랐을 때만
  };
};
```

- 저장 창에서 넣을 것을 고릅니다: 지도·질문·답변 예시(늘), 소개 글과 비교(`notes`·`compare`), 준비됨과 채점 기준(`known`·`points`), 오답노트(`notebook`, 기본은 뺌). 비공개 저장소는 코드가 들어간다고 알립니다.
- 불러올 때 `saved`의 칸은 하나씩 형식을 확인하고, 이 브라우저에 이미 같은 칸이 있으면 덮지 않습니다. `known`은 있던 표시와 합칩니다.
- 글꼴은 `frontend/public/fonts/VibeOnPdfSans-*.ttf`(Pretendard에서 만든 OFL 글꼴)를 저장할 때만 받아 PDF에 넣습니다.

- 본문: 1분 소개, 영역과 기능의 설명, 선택·대안·한계, 질문 15개와 두 답변, 준비 상태. 한글 글꼴을 PDF에 포함합니다.
- 첨부 파일 `project.json`: `ProjectArchive` 전체(UTF-8). 화면 복원은 이 첨부만 사용합니다.
- 불러올 때: 20MB를 넘는 파일은 거절합니다. PDF는 믿을 수 없는 입력이므로 `project.json`의 형식과 지도 조건을 검사하고, 내용은 글자로만 화면에 보여 줍니다. 모르는 `version`은 안내하고 열지 않습니다.

## POST /api/interview/points: 채점 기준이 없는 질문의 핵심 만들기

면접관 모드는 [면접 질문] 목록 전체에서 질문을 고릅니다. 분석 결과의 `interview`에 채점 기준이 없는 질문은 처음 물을 때(또는 [면접 질문]에서 펼칠 때) 이 API로 꼭 짚을 핵심을 만듭니다. 화면은 질문마다 한 번만 부르고 이 브라우저(localStorage `vibeon-points:*`)에 저장합니다.

```ts
type PointsRequest = {
  question: string;                    // 질문(q)
  strong: string;                      // 납득되는 답변
  weak?: string;                       // 얕은 답변
  followUp?: string;
  sources?: { path: string; startLine: number; source: string }[];  // 그 질문이 있는 기능의 코드
};

type PointsResponse = {
  points: { label: string; why: string; follow: string; keywords: string[] }[];  // 2~3개, InterviewItem.points와 같은 모양
};
```

- 로그인한 사람만 씁니다(401). 예시 프로젝트는 `lib/mock/interview.ts`에 18개 질문의 채점 기준을 미리 적어 두어 부르지 않습니다.
- 핵심은 납득되는 답변에 있는 내용에서만 고릅니다. 개수가 2~3개가 아니거나 칸이 비었거나 너무 길면 한 번 더 묻고, 그래도 안 되면 502입니다.
- 질문과 납득되는 답변이 비면 422, 보낸 글과 코드가 12,000자를 넘으면 413입니다. 받은 글과 코드는 저장하지 않습니다.
- 실패하면 화면은 납득되는 답변의 문장을 핵심으로 써서 이어 갑니다(이유는 비고, 꼬리 질문은 질문의 `followUp`).
