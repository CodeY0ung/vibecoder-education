import { allNodes } from "./data";
import type { InterviewItem, Question } from "../types";

export type Point = {
  label: string;
  /** 시연용 판정: 공백을 지운 소문자 답변에 이 단어가 있으면 짚은 것으로 본다. */
  match: RegExp;
  why: string;
  follow: string;
};

export type Item = { q: Question; path: string[]; where: string; points: Point[] };

const rubric: [string, Point[]][] = [
  [
    "root-1",
    [
      { label: "어떤 서비스인지", match: /스터디|모임|모집/, why: "문제를 먼저 말해야 나머지가 이해됩니다.", follow: "그래서 누가, 무엇을 하려고 쓰는 서비스인가요?" },
      { label: "기술 구성", match: /next|넥스트|postgre|포스트그레|prisma|프리즈마|리액트|react/, why: "어떤 기술로 어떻게 나눴는지가 다음 질문의 출발점입니다.", follow: "화면, 서버, 데이터베이스는 각각 무엇으로 만들었나요?" },
      { label: "가장 어려웠던 결정", match: /동시|정원|트랜잭션|격리|어려|신경/, why: "면접관은 직접 고민한 지점을 듣고 싶어 합니다.", follow: "만들면서 가장 신경 쓴 문제는 무엇이었나요?" },
    ],
  ],
  [
    "join-1",
    [
      { label: "경쟁 상태가 생기는 이유", match: /경쟁|둘다|두명다|레이스|동시에(조회|읽|통과)|초과/, why: "if문 확인만으로는 두 요청이 모두 통과할 수 있습니다.", follow: "if문으로 정원을 확인하는데 왜 문제가 생길 수 있죠?" },
      { label: "트랜잭션과 격리 수준", match: /트랜잭션|serializable|시리얼라이저블|직렬|격리|잠금|락/, why: "실제로 무엇이 막아 주는지 말해야 합니다.", follow: "그 문제를 코드에서는 무엇으로 막았나요?" },
      { label: "남은 한계", match: /재시도|실패|한계|오류|에러|성능/, why: "한계를 아는지가 깊이를 가릅니다.", follow: "충돌이 감지된 요청은 어떻게 되나요? 아쉬운 점은 없나요?" },
    ],
  ],
  [
    "feed-2",
    [
      { label: "N+1의 정의", match: /추가(쿼리|조회)|마다|여러번|21번|스물한|n번/, why: "목록 1번에 항목 수만큼 쿼리가 더 나가는 문제입니다.", follow: "쿼리가 몇 번 나가기에 문제라고 하는 건가요?" },
      { label: "해결한 방법", match: /count|카운트|include|인클루드|함께|한번에|조인/, why: "이 코드에서 쓴 방법을 짚어야 합니다.", follow: "이 목록 화면에서는 인원수를 어떻게 가져왔나요?" },
    ],
  ],
  [
    "oauth-1",
    [
      { label: "즉시 무효화", match: /삭제|무효|로그아웃|강제|만료시/, why: "DB 세션의 가장 큰 장점입니다.", follow: "DB 세션이면 할 수 있는데 JWT로는 어려운 일이 뭔가요?" },
      { label: "치르는 비용", match: /비용|조회|부하|느|성능/, why: "장점만 말하면 선택한 것이 아니라 외운 것처럼 들립니다.", follow: "그 선택 때문에 치르는 비용은 무엇인가요?" },
    ],
  ],
  [
    "create-1",
    [
      { label: "프론트 검증은 우회 가능", match: /우회|직접(호출|요청)|api를?직접|브라우저없|조작|postman|포스트맨/, why: "서버 검증이 필요한 근본 이유입니다.", follow: "프론트에서 막았는데 어떻게 잘못된 값이 들어올 수 있죠?" },
      { label: "서버가 지키는 것", match: /무결|zod|조드|스키마|ownerid|주입|제거|서버(가|에서)책임/, why: "서버 검증이 구체적으로 무엇을 지키는지 말해야 합니다.", follow: "서버의 검증은 이 코드에서 무엇을 지켜 주나요?" },
    ],
  ],
  [
    "root-2",
    [
      { label: "직접 확인한 문제", match: /동시|정원|확인|검증|테스트|발견/, why: "구체적인 사례 하나가 가장 설득력 있습니다.", follow: "AI가 만든 코드에서 본인이 직접 확인한 문제가 있나요?" },
      { label: "판단의 근거", match: /이유|때문|그래서|판단|선택|적용/, why: "무엇을 왜 골랐는지가 본인의 몫입니다.", follow: "그때 왜 그 방법을 선택했나요?" },
    ],
  ],
  [
    "root-3",
    [
      { label: "한 저장소의 장점", match: /같이|함께|한번에|빠르|간단|배포/, why: "지금 규모에서 왜 이 구조가 맞았는지가 먼저입니다.", follow: "화면과 API를 한 저장소에 두어서 얻은 점은 무엇인가요?" },
      { label: "치르는 비용", match: /따로|확장|어렵|단점|한계/, why: "장점만 말하면 고민하지 않은 것처럼 들립니다.", follow: "이 구조의 단점은 무엇인가요?" },
      { label: "나눌 시점", match: /모바일|앱|여러곳|나누|분리|커지/, why: "언제 바꿀지 기준이 있어야 판단한 구조입니다.", follow: "어떤 상황이 오면 나누시겠어요?" },
    ],
  ],
  [
    "web-1",
    [
      { label: "나누는 기준", match: /상태|이벤트|브라우저|onclick|usestate|클릭/, why: "무엇이 있으면 클라이언트인지 기준을 말해야 합니다.", follow: "어떤 코드가 있으면 클라이언트 컴포넌트가 되나요?" },
      { label: "경계를 작게 둔 이유", match: /번들|작게|아래|최소|가볍|성능/, why: "클라이언트 경계를 어디에 두는지가 실력을 보여 줍니다.", follow: "클라이언트 부분을 작게 두면 무엇이 좋아지나요?" },
    ],
  ],
  [
    "join-button-1",
    [
      { label: "버튼만으로는 못 막음", match: /아니|여러탭|직접|api|우회|못막/, why: "화면의 막기는 다른 경로를 막지 못합니다.", follow: "버튼을 막아도 중복 요청이 들어올 수 있는 경로는요?" },
      { label: "실제 방어는 DB 제약", match: /유니크|unique|제약|db|데이터베이스/, why: "최종 방어선이 어디인지 말해야 합니다.", follow: "그렇다면 실제로 중복을 막는 것은 무엇인가요?" },
      { label: "버튼의 역할", match: /경험|ux|사용자|실수|안내/, why: "버튼 비활성화가 하는 일을 구분하면 이해가 깊어 보입니다.", follow: "그럼 버튼 비활성화는 왜 두었나요?" },
    ],
  ],
  [
    "join-button-2",
    [
      { label: "버튼이 계속 잠기는 문제", match: /pending|펜딩|잠기|안풀|예외|throw|멈/, why: "코드에서 실제로 생기는 버그를 찾아야 합니다.", follow: "요청 중에 오류가 나면 버튼은 어떻게 되나요?" },
      { label: "고치는 방법", match: /finally|파이널리|try|트라이|catch|캐치/, why: "무엇으로 고칠지 구체적으로 말해야 합니다.", follow: "그 문제를 코드로 어떻게 고치겠습니까?" },
      { label: "오류 보여 주기", match: /alert|얼럿|알림|표시|메시지|안내/, why: "사용자가 보는 화면까지 생각하는지 봅니다.", follow: "실패했을 때 사용자에게는 무엇을 보여 주겠습니까?" },
    ],
  ],
  [
    "api-1",
    [
      { label: "처리 순서", match: /인증.*검증|세션.*검증|순서|먼저/, why: "인증, 검증, 권한, 저장 순서가 뼈대입니다.", follow: "요청이 들어오면 무엇부터 확인하나요?" },
      { label: "권한과 규칙 확인", match: /권한|규칙|정원|ownerid|인가/, why: "입력이 맞아도 해도 되는 일인지 따로 봐야 합니다.", follow: "입력이 맞으면 바로 저장하나요?" },
      { label: "단계별 상태 코드", match: /401|400|409|403|상태코드/, why: "실패 이유마다 다른 응답을 주는 것이 API 설계의 기본입니다.", follow: "실패하면 어떤 상태 코드를 돌려주나요?" },
    ],
  ],
  [
    "join-2",
    [
      { label: "지금 생기는 일", match: /재시도|오류|그대로|실패/, why: "지금 코드가 어떻게 동작하는지부터 정확히 말해야 합니다.", follow: "지금은 충돌로 실패한 사람에게 무엇이 보이나요?" },
      { label: "서버에서 다시 시도", match: /다시시도|재시도|몇번|retry|리트라이/, why: "직렬화 충돌은 다시 시도하면 대부분 풀립니다.", follow: "충돌로 실패한 요청을 서버에서 어떻게 처리하겠습니까?" },
      { label: "정원 마감과 구분", match: /409|구분|정원|안내|마감/, why: "사용자는 자리가 없는지, 잠시 막힌 것인지 알아야 합니다.", follow: "정원이 찬 경우와 어떻게 구분해서 보여 주겠습니까?" },
    ],
  ],
  [
    "auth-1",
    [
      { label: "인증의 뜻", match: /누구|신원|세션|로그인/, why: "인증이 무엇을 확인하는지 정확히 말해야 합니다.", follow: "인증은 정확히 무엇을 확인하나요?" },
      { label: "인가의 뜻", match: /해도되|권한|허락|인가/, why: "인가는 인증과 다른 질문에 답합니다.", follow: "로그인한 사람이면 무엇이든 해도 되나요?" },
      { label: "이 프로젝트의 예", match: /ownerid|오너|삭제|본인|주인/, why: "내 코드의 예가 있어야 외운 답이 아닙니다.", follow: "이 프로젝트에서 인가를 확인하는 곳의 예를 들어 주세요." },
    ],
  ],
  [
    "oauth-3",
    [
      { label: "한계 인정", match: /한계|맞습|맞아|못|불편/, why: "압박 질문은 먼저 한계를 인정하는지 봅니다.", follow: "그 점이 한계라는 건 인정하시나요?" },
      { label: "그렇게 고른 이유", match: /비밀번호|보관|저장|직접|보안/, why: "한계를 감수한 이유가 있어야 선택입니다.", follow: "그런데도 GitHub 로그인만 둔 이유는요?" },
      { label: "넓힐 방법", match: /제공자|provider|프로바이더|추가|구글|카카오|auth\.?js/, why: "고칠 길을 알고 있는지가 마지막 점수입니다.", follow: "사용자층이 넓어지면 어떻게 하시겠어요?" },
    ],
  ],
  [
    "oauth-2",
    [
      { label: "동의와 일회용 코드", match: /동의|코드|콜백|callback|redirect|리다이렉트/, why: "OAuth 흐름의 첫 부분을 순서대로 말해야 합니다.", follow: "GitHub에서 동의하면 우리 서버로 무엇이 돌아오나요?" },
      { label: "서버에서 토큰 교환", match: /토큰|token|secret|시크릿|교환/, why: "토큰 교환은 서버에서만 해야 합니다.", follow: "그 코드로 서버는 무엇을 하나요?" },
      { label: "우리 세션 만들기", match: /세션|session|사용자정보|가입/, why: "로그인의 끝은 우리 서비스의 세션입니다.", follow: "토큰을 받은 다음에는 무엇을 하나요?" },
    ],
  ],
  [
    "db-1",
    [
      { label: "관계가 있는 데이터", match: /관계|다대다|조인|join|사용자와모임/, why: "데이터 모양이 DB 선택의 첫 이유입니다.", follow: "이 서비스의 데이터는 어떤 모양인가요?" },
      { label: "정합성과 트랜잭션", match: /정합|트랜잭션|제약|정원|무결/, why: "정원 제한처럼 틀리면 안 되는 값이 있습니다.", follow: "틀리면 안 되는 값은 무엇이고 DB가 어떻게 지켜 주나요?" },
    ],
  ],
  [
    "schema-1",
    [
      { label: "등호 조건 먼저", match: /status|상태|등호|좁히|필터/, why: "복합 인덱스는 앞 열부터 씁니다.", follow: "왜 status를 앞에 두었나요?" },
      { label: "정렬이 필요 없음", match: /정렬|createdat|순서대로|order/, why: "두 번째 열 덕분에 정렬을 따로 하지 않습니다.", follow: "createdAt을 뒤에 두면 무엇이 좋아지나요?" },
      { label: "쓰기 비용", match: /쓰기|갱신|비용|느려|insert/, why: "인덱스에도 대가가 있다는 것을 아는지 봅니다.", follow: "인덱스를 걸어서 생기는 단점은 없나요?" },
    ],
  ],
  [
    "schema-2",
    [
      { label: "세면 항상 정확함", match: /정확|세|count|카운트|행/, why: "지금 방식의 장점부터 말해야 합니다.", follow: "지금처럼 Member 행을 세면 무엇이 좋은가요?" },
      { label: "컬럼으로 두면 불일치 위험", match: /불일치|갱신|같이|틀어|동기/, why: "저장된 숫자는 함께 고쳐야 해서 틀어질 수 있습니다.", follow: "인원수를 컬럼으로 두면 어떤 문제가 생기나요?" },
      { label: "도입할 시점", match: /병목|느려|느리|그때|조회가많/, why: "언제 바꿀지 기준이 있어야 판단입니다.", follow: "어떤 때가 오면 컬럼으로 바꾸겠습니까?" },
    ],
  ],
];

export const items: Item[] = rubric.map(([id, points]) => {
  for (const { node, path } of allNodes()) {
    const q = node.questions.find((x) => x.id === id);
    if (q) return { q, path, where: node.name, points };
  }
  throw new Error("질문을 찾을 수 없습니다: " + id);
});

/** 실제 분석 결과의 면접 항목. 질문은 지도에서 id로 찾고, 못 찾은 항목은 뺀다. */
export function realItems(interview: InterviewItem[]): Item[] {
  const nodes = allNodes();
  return interview.flatMap((item) => {
    const found = nodes.find(({ node }) => node.questions.some((q) => q.id === item.questionId));
    const q = found?.node.questions.find((x) => x.id === item.questionId);
    if (!found || !q) return [];
    const points = item.points.map((p) => {
      const words = p.keywords.filter(Boolean).map((k) => k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
      // 서버 판정이 실패했을 때 쓰는 단어 판정. 단어가 없으면 아무것도 맞지 않는다
      return { label: p.label, why: p.why, follow: p.follow, match: new RegExp(words.length ? words.join("|") : "(?!)") };
    });
    return [{ q, path: item.path, where: found.node.name, points }];
  });
}

export function judge(item: Item, said: string): boolean[] {
  const t = said.toLowerCase().replace(/\s/g, "");
  return item.points.map((p) => p.match.test(t));
}
