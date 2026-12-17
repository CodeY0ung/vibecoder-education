"use client";
// 면접 준비 [선택 이유]의 "② 다른 방법은요?". 윤성혜 담당.
// 다른 방법을 하나씩 나눠 보여 주고, 마우스를 올리면 고른 방법과의 비교를 글자 위에 띄운다.
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { isExample } from "@/lib/mock/data";
import { isSentence, methodName } from "./why";
import type { CompareRequest, CompareResponse, Comparison, MapNode } from "@/lib/types";
import { useSignedIn } from "../interview/signedIn";

const TIP_WIDTH = 360;
const WAIT_MS = 45_000;
const STORE = "vibeon-compare:";

/** "A, 또는 B"처럼 한 줄에 적힌 다른 방법을 나눈다. 괄호 안의 쉼표(예: Express, Spring)는 나누지 않는다 */
export function splitAlternatives(text: string): string[] {
  const parts: string[] = [];
  let depth = 0;
  let current = "";
  for (const ch of text) {
    if ("(（[".includes(ch)) depth += 1;
    if (")）]".includes(ch)) depth = Math.max(0, depth - 1);
    if (depth === 0 && ",;、".includes(ch)) {
      parts.push(current);
      current = "";
    } else current += ch;
  }
  parts.push(current);
  return parts
    .flatMap((p) => p.split(/\s+또는\s+/))
    .map((p) => p.trim().replace(/^또는\s+/, "").replace(/[.。]$/, "").trim())
    .filter(Boolean);
}

/** 예시 프로젝트의 비교. AI를 부르지 않고 바로 보여 준다(일반 기술 지식으로 쓴 예시) */
const EXAMPLE: Record<string, Omit<Comparison, "alternative">> = {
  "SELECT ... FOR UPDATE로 모임 행 잠그기": {
    whyMine: "잠글 행을 코드에서 따로 고르지 않아도 데이터베이스가 동시에 들어온 요청 중 하나만 통과시켜서, 잠금을 빠뜨리는 실수가 생기지 않습니다.",
    whenBetter: "같은 모임에 신청이 몰려 충돌이 잦으면, 실패 뒤 다시 시도하는 것보다 차례로 기다리게 하는 행 잠금이 사용자에게 오류를 덜 보여 줍니다.",
  },
  "인원수 컬럼을 조건부로 증가시키기": {
    whyMine: "참여 기록을 넣는 일과 정원을 확인하는 일을 한 트랜잭션 안에서 함께 지켜서, 둘이 서로 어긋날 걱정이 없습니다.",
    whenBetter: "인원수 하나만 맞으면 되는 단순한 경우에는 수정 한 줄로 끝나서 더 빠르고, 충돌로 실패하는 일도 없습니다.",
  },
  "이메일/비밀번호 직접 구현": {
    whyMine: "비밀번호를 서버에 저장하지 않아서, 암호화나 비밀번호 재설정 같은 보안 작업을 직접 만들고 지킬 필요가 없습니다.",
    whenBetter: "GitHub 계정이 없는 사용자도 많이 받아야 하거나, 외부 서비스에 기대지 않고 가입 과정을 직접 정해야 할 때 낫습니다.",
  },
  "JWT 세션": {
    whyMine: "세션을 DB에 두면 로그아웃이나 계정 정지 때 서버에서 바로 끊을 수 있습니다. JWT는 만료되기 전까지 끊기가 어렵습니다.",
    whenBetter: "서버가 여러 대로 늘어나 요청마다 DB를 보기 부담스러울 때는, DB를 보지 않고 확인하는 JWT가 가볍습니다.",
  },
  "React 프론트와 별도 백엔드 서버(Express, Spring 등)": {
    whyMine: "화면과 서버 코드를 한 저장소에서 같이 고치고 한 번에 배포해서, 작은 팀이 관리할 것이 적습니다.",
    whenBetter: "백엔드를 모바일 앱 같은 여러 곳에서 함께 쓰거나, 프론트와 백엔드를 다른 팀이 따로 맡을 때는 나누는 편이 낫습니다.",
  },
};

type State = { status: "idle" | "loading" | "error"; message?: string } | { status: "ready"; items: Comparison[] };
type Tip = { index: number; left: number; top: number; above: boolean };

/** 비교를 저장하는 키. PDF 내보내기·불러오기(projectPdf.ts)도 이 키를 쓴다 */
export const compareKey = (node: MapNode) => `${STORE}${node.id}:${node.why!.choice}:${node.why!.alternative}`;
const keyOf = compareKey;

function saved(node: MapNode, alternatives: string[]): Comparison[] | null {
  if (isExample()) {
    const items = alternatives.map((a) => (EXAMPLE[a] ? { alternative: a, ...EXAMPLE[a] } : null));
    return items.every(Boolean) ? (items as Comparison[]) : null;
  }
  try {
    const items = JSON.parse(localStorage.getItem(keyOf(node)) ?? "null") as Comparison[] | null;
    return items && items.length === alternatives.length ? items : null;
  } catch {
    return null;
  }
}

export function Alternatives({ node }: { node: MapNode }) {
  const why = node.why!;
  // 실제 분석 결과는 다른 방법을 문장 하나로 적어서, 쉼표로 나누지 않고 통째로 하나로 본다
  const alternatives = isSentence(why.alternative) ? [why.alternative.trim()] : splitAlternatives(why.alternative);
  const [state, setState] = useState<State>({ status: "idle" });
  const [tip, setTip] = useState<Tip | null>(null);
  // 비교는 LLM 비용이 들어 로그인한 사람만 만든다. 미리 적은 예시와 저장한 비교는 손님도 본다
  const signed = useSignedIn();

  useEffect(() => {
    if (!tip) return;
    const hide = () => setTip(null);
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    return () => { window.removeEventListener("scroll", hide, true); window.removeEventListener("resize", hide); };
  }, [tip]);

  async function load() {
    const ready = saved(node, alternatives);
    if (ready) {
      setState({ status: "ready", items: ready });
      return;
    }
    if (signed === false) {
      setState({ status: "error", message: "로그인하면 비교를 볼 수 있어요." });
      return;
    }
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), WAIT_MS);
    const body: CompareRequest = {
      name: node.name, summary: node.summary, choice: why.choice, reason: node.pitch ?? "", alternatives, limit: why.limit,
    };
    setState({ status: "loading" });
    try {
      const made = await api<CompareResponse>("/api/interview/compare", { method: "POST", body: JSON.stringify(body), signal: stop.signal });
      try { localStorage.setItem(keyOf(node), JSON.stringify(made.comparisons)); } catch { /* 저장이 막혀도 이번에는 보여 준다 */ }
      setState({ status: "ready", items: made.comparisons });
    } catch (e) {
      setState({
        status: "error",
        message: stop.signal.aborted ? "AI 응답이 시간 안에 오지 않았습니다." : e instanceof Error && e.message ? e.message : "",
      });
    } finally {
      clearTimeout(timer);
    }
  }

  function show(index: number, el: HTMLElement) {
    const boxes = el.getClientRects();
    const first = boxes[0] ?? el.getBoundingClientRect();
    const last = boxes[boxes.length - 1] ?? first;
    const above = first.top > 260;
    setTip({ index, left: Math.max(8, Math.min(first.left, window.innerWidth - TIP_WIDTH - 8)), top: above ? first.top - 8 : last.bottom + 8, above });
    if (state.status === "idle" || state.status === "error") void load();
  }

  if (alternatives.length === 0) return <>{why.alternative}</>;
  const item = tip && state.status === "ready" ? state.items[tip.index] : null;
  const label = { display: "block", color: "var(--mark-on-inverse)", fontSize: ".8rem" } as const;

  return (
    <>
      <ul style={{ margin: 0, paddingLeft: "1.1rem", listStyle: "disc" }}>
        {alternatives.map((a, i) => (
          <li key={a} style={{ marginBottom: ".15rem" }}>
            <span
              tabIndex={0}
              aria-describedby={tip?.index === i ? `cmp-${node.id}` : undefined}
              onMouseEnter={(e) => show(i, e.currentTarget)}
              onMouseLeave={() => setTip(null)}
              onFocus={(e) => show(i, e.currentTarget)}
              onBlur={() => setTip(null)}
              style={{
                cursor: "help",
                borderBottom: "2px dotted var(--muted)",
                borderRadius: 2,
                background: tip?.index === i ? "var(--mark-soft)" : undefined,
              }}
            >
              {a}
            </span>
          </li>
        ))}
      </ul>
      {tip && (
        <div
          id={`cmp-${node.id}`}
          role="tooltip"
          style={{
            position: "fixed",
            left: tip.left,
            top: tip.top,
            transform: tip.above ? "translateY(-100%)" : undefined,
            width: TIP_WIDTH,
            maxWidth: "calc(100vw - 16px)",
            zIndex: 50,
            pointerEvents: "none",
            background: "var(--inverse)",
            color: "var(--on-inverse)",
            borderRadius: 10,
            padding: ".75rem .9rem",
            fontSize: ".85rem",
            lineHeight: 1.6,
            boxShadow: "0 8px 24px rgb(0 0 0 / .25)",
          }}
        >
          {item ? (
            <>
              <b style={label}>{methodName(why) ? `왜 내가 고른 방법(${methodName(why)})이 나은가` : "왜 내가 고른 방법이 나은가"}</b>
              {item.whyMine}
              <b style={{ ...label, marginTop: ".45rem" }}>이 방법이 더 나을 때</b>
              {item.whenBetter}
              <small style={{ display: "block", marginTop: ".55rem", fontSize: ".72rem", opacity: 0.65 }}>
                내 코드에서 직접 확인한 내용은 아니고 일반 기술 지식에 근거함
              </small>
            </>
          ) : state.status === "error" ? (
            <>비교를 만들지 못했습니다. {state.message} 마우스를 다시 올리면 다시 시도합니다.</>
          ) : (
            <>비교를 만드는 중입니다…</>
          )}
        </div>
      )}
    </>
  );
}
