"use client";
// 면접 준비 [면접 질문]. 윤성혜 담당. 질문을 누르면 답변과 설명이 펼쳐지고, 코드는 따로 있는 버튼으로 지도에서 본다
import { useEffect, useState } from "react";
import { isExample } from "@/lib/mock/data";
import { judge, type Point } from "@/lib/mock/interview";
import type { InterviewItem, MapNode, Question } from "@/lib/types";
import { FILL_QUESTION } from "../assistant/Assistant";
import { LEVEL_NAMES } from "../interview/levels";
import { itemOf, makePoints, steps } from "../interview/rubric";
import { useSignedIn } from "../interview/signedIn";

type Found = { node: MapNode; path: string[] };
type Entry = { q: Question; node: MapNode; path: string[] };

const levelOf = (q: Question) => q.level ?? 2;
const LEVEL_STYLE = {
  1: {},
  2: { background: "var(--mark-soft)" },
  3: { background: "var(--ink)", color: "var(--paper)" },
} as const;

/** 프로젝트 전체 질문을 먼저 두고, 그 아래는 맨 위 부분(화면, API 같은)별로 묶는다. 묶음 안에서는 쉬운 질문부터 */
function grouped(nodes: Found[]): { title: string; items: Entry[] }[] {
  const root = nodes.find(({ path }) => path.length === 0);
  const groups = new Map<string, { title: string; items: Entry[] }>();
  for (const { node, path } of nodes) {
    const key = path[0] ?? "";
    const top = key ? nodes.find((n) => n.path.length === 1 && n.path[0] === key)?.node : root?.node;
    if (!groups.has(key)) groups.set(key, { title: key ? top?.name ?? node.name : "소개와 전체 구조", items: [] });
    groups.get(key)!.items.push(...node.questions.map((q) => ({ q, node, path })));
  }
  return [...groups.values()]
    .filter((g) => g.items.length > 0)
    .map((g) => ({ ...g, items: g.items.map((x, i) => [x, i] as const).sort((a, b) => levelOf(a[0].q) - levelOf(b[0].q) || a[1] - b[1]).map(([x]) => x) }));
}

/** 난이도별로 면접관이 확인하려는 것 */
const WATCH = {
  1: "개념을 외운 말이 아니라 내 프로젝트의 예로 정확히 설명할 수 있는지 봅니다.",
  2: "왜 그렇게 만들었는지, 그 방법이 무엇을 막아 주는지 설명할 수 있는지 봅니다. 기술 이름만 말하면 꼬리 질문이 이어집니다.",
  3: "한계를 숨기지 않고 인정한 뒤, 어떻게 고칠지 구체적으로 말하는지 봅니다. 당황하지 않는 태도도 함께 봅니다.",
} as const;

const same = (s: string) => s.replace(/\s/g, "");
const arrow = { flex: "none", width: "auto", border: "2px solid var(--ink)", borderRadius: 8, padding: ".15rem .55rem", fontSize: "1rem", fontWeight: 700, background: "var(--paper)", color: "var(--ink)", cursor: "pointer" } as const;
const cell = (first: boolean) => ({ padding: ".75rem 0", borderTop: first ? undefined : "1px solid var(--line)" }) as const;
const hintStyle = { display: "block", fontWeight: 400, color: "var(--muted)", fontSize: ".78rem", whiteSpace: "normal", overflowWrap: "anywhere" } as const;
const chip = { display: "inline-block", border: "1.5px solid var(--ink)", borderRadius: 999, padding: "0 .55rem", margin: "0 .3rem .3rem 0", fontSize: ".82rem", fontWeight: 700 } as const;

function Row({ title, hint, first = false, children }: { title: string; hint?: string; first?: boolean; children: React.ReactNode }) {
  return (
    <div style={{ display: "contents" }}>
      <dt style={{ ...cell(first), fontWeight: 800 }}>{title}{hint && <small style={hintStyle}>{hint}</small>}</dt>
      <dd style={{ ...cell(first), margin: 0 }}>{children}</dd>
    </div>
  );
}

type Rubric = { points: Point[]; state: "ready" | "making" | "fallback" | "login" };

/** 질문의 채점 기준. 없으면 로그인한 사람에게만 처음 한 번 만들어 이 브라우저에 저장한다 */
function useRubric(q: Question, real: InterviewItem[] | null): Rubric {
  const signed = useSignedIn();
  const item = itemOf(q, real);
  const [made, setMade] = useState<Rubric | null>(null);
  const missing = !!item && item.points.length === 0;
  useEffect(() => {
    if (!missing || !item || signed !== true) return;
    let live = true;
    setMade({ points: [], state: "making" });
    makePoints(item).then((r) => live && setMade({ points: r.points, state: r.made ? "ready" : "fallback" }));
    return () => {
      live = false;
    };
    // 질문이 바뀌거나 로그인했을 때만 다시 만든다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q.id, missing, signed]);
  if (!item || !missing) return { points: item?.points ?? [], state: "ready" };
  if (signed === false) return { points: [], state: "login" };
  return made ?? { points: [], state: "making" };
}

/** 질문을 펼친 칸. 면접관이 보려는 것 → 짚을 것(이유·꼬리 질문) → 답하는 순서 → 아쉬운 답 → 나온 곳 → 이어질 질문 */
function Detail({
  q, node, listed, askLater, real,
}: { q: Question; node: MapNode; listed: Set<string>; askLater: (question: string) => void; real: InterviewItem[] | null }) {
  const level = levelOf(q);
  const rubric = useRubric(q, real);
  const points = rubric.points;
  const missed = rubric.state === "ready" && points.length
    ? points.filter((_, i) => !judge({ q, path: [], where: "", points }, q.weak)[i]).map((p) => p.label)
    : [];
  const followUp = q.followUp || points[0]?.follow;
  const notes = node.code?.notes ?? [];
  return (
    <dl style={{ display: "grid", gridTemplateColumns: "minmax(8rem, 10rem) 1fr", columnGap: "1.2rem", margin: 0, lineHeight: 1.7 }}>
      <Row title="면접관이 보려는 것" hint={`${LEVEL_NAMES[level]} 질문`} first>{WATCH[level]}</Row>
      <Row title="꼭 짚을 것" hint={points.length ? `${points.length}가지 · 이유와 꼬리 질문` : undefined}>
        {rubric.state === "making" && <span style={{ color: "var(--muted)" }}>이 질문에서 꼭 짚을 것을 만드는 중이에요…</span>}
        {rubric.state === "login" && <span style={{ color: "var(--muted)" }}>로그인하면 이 질문에서 꼭 짚을 것과 꼬리 질문을 만들어 드려요.</span>}
        {points.length > 0 && (
          <ul style={{ margin: 0, listStyle: "none", padding: 0 }}>
            {points.map((p) => (
              <li key={p.label} style={{ marginBottom: ".55rem" }}>
                <b>☐ {p.label}</b>
                {p.why && <small style={{ ...hintStyle, marginLeft: "1.3rem" }}>{p.why}</small>}
                {p.follow && (
                  <small style={{ ...hintStyle, marginLeft: "1.3rem", color: "var(--ink)" }}>
                    <b style={{ fontWeight: 700 }}>빠뜨리면 이어질 질문</b> “{p.follow}”
                  </small>
                )}
              </li>
            ))}
          </ul>
        )}
        {rubric.state === "fallback" && (
          <small style={hintStyle}>AI가 핵심을 만들지 못해 납득되는 답변의 문장으로 대신했어요. 다음에 펼치면 다시 만들어요.</small>
        )}
      </Row>
      <Row title="이렇게 답해 보세요" hint="이 순서로 말하기">
        <ol style={{ margin: 0, background: "var(--mark-soft)", borderRadius: 8, padding: ".6rem .9rem .6rem 2.1rem", listStyle: "decimal" }}>
          {steps(q.strong).map((line, i) => <li key={i}>{line}</li>)}
        </ol>
      </Row>
      <Row title="이렇게 답하면 아쉬워요" hint="흔한 답">
        <div style={{ background: "var(--soft)", borderRadius: 8, padding: ".6rem .9rem" }}>&ldquo;{q.weak}&rdquo;</div>
        {missed.length > 0 && <small style={{ display: "block", marginTop: ".35rem", color: "var(--bad)" }}>빠진 것: {missed.join(", ")}</small>}
      </Row>
      <Row title="이 질문이 나온 곳" hint={`${node.name} · ${node.tech}`}>
        <p style={{ margin: "0 0 .4rem" }}><b>하는 일</b> {node.summary}</p>
        {node.pitch && <p style={{ margin: "0 0 .5rem" }}><b>만든 방법</b> {node.pitch}</p>}
        {notes.length > 0 && (
          <>
            <b style={{ display: "block", fontSize: ".85rem", marginBottom: ".25rem" }}>코드에서 볼 곳</b>
            {notes.map((n) => <span key={`${n.from}-${n.title}`} title={n.body} style={chip}>{n.title}</span>)}
          </>
        )}
      </Row>
      {followUp && (
        <Row title="이어서 나올 질문" hint="미리 한 문장으로">
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "1rem", borderLeft: "4px solid var(--ink)", background: "var(--soft)", borderRadius: 6, padding: ".4rem .8rem" }}>
            <span>{followUp}</span>
            {!listed.has(same(followUp)) && (
              <button
                type="button"
                onClick={() => askLater(followUp)}
                title="말로 물어보기로 이어서 묻기"
                aria-label={`말로 물어보기로 이어서 묻기: ${followUp}`}
                style={arrow}
              >
                →
              </button>
            )}
          </div>
        </Row>
      )}
    </dl>
  );
}

export function Questions({
  nodes, known, onToggle, go, focus, real = null,
}: {
  nodes: Found[]; known: Set<string>; onToggle?: (id: string) => void; go: (path: string[]) => void; focus: string | null;
  real?: InterviewItem[] | null;
}) {
  const [open, setOpen] = useState<string | null>(null);  // 한 번에 하나만 펼친다
  const groups = grouped(nodes);
  const total = groups.reduce((n, g) => n + g.items.length, 0);
  // 이어질 질문이 면접 질문 목록에 없으면 말로 물어보기로 넘긴다
  const listed = new Set(groups.flatMap((g) => g.items.map(({ q }) => same(q.q))));
  const ready = groups.reduce((n, g) => n + g.items.filter(({ q }) => known.has(q.id)).length, 0);

  // [선택 이유]에서 질문을 눌러 넘어오면 그 질문을 펼쳐 둔다
  useEffect(() => {
    if (focus) setOpen(focus);
  }, [focus]);

  const toggle = (id: string) => setOpen((now) => (now === id ? null : id));

  return (
    <section>
      <h2>면접 질문 {total}개</h2>
      <p className="hint">
        {ready === total && total > 0 ? "모든 질문을 준비했습니다. " : ready > 0 ? `${ready}개 준비됨. ` : ""}
        질문을 누르면 답변과 설명이 펼쳐집니다. 코드는 오른쪽 → 버튼으로 확인하세요.
        {onToggle && " 답할 수 있게 된 질문은 \"준비됨\"에 체크하세요. 면접관 모드에서 핵심을 다 짚으면 저절로 체크돼요."}
      </p>
      {groups.map((g, gi) => (
        <div key={g.title}>
          <h3 style={{ margin: "1rem 0 .4rem", fontSize: "1rem" }}>{gi + 1}. {g.title}</h3>
          <ul className="todo">
            {g.items.map(({ q, node, path }) => {
              const isOpen = open === q.id;
              const level = levelOf(q);
              return (
                <li
                  key={q.id}
                  id={`q-${q.id}`}
                  data-ready={known.has(q.id)}
                  style={focus === q.id ? { outline: "3px solid var(--mark-line)", borderRadius: 8 } : undefined}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: ".6rem", background: focus === q.id ? "var(--mark-soft)" : "var(--paper)", borderRadius: isOpen ? "8px 8px 0 0" : 8, paddingRight: ".8rem" }}>
                    <button
                      type="button"
                      aria-expanded={isOpen}
                      aria-controls={`qa-${q.id}`}
                      onClick={() => toggle(q.id)}
                      style={{ flex: 1, background: "transparent", alignItems: "center" }}
                    >
                      <b aria-hidden style={{ fontSize: ".75rem", width: ".8rem" }}>{isOpen ? "▾" : "▸"}</b>
                      <b style={{ flex: "none", fontSize: ".72rem", border: "1.5px solid var(--ink)", borderRadius: 999, padding: "0 .45rem", ...LEVEL_STYLE[level] }}>
                        {LEVEL_NAMES[level]}
                      </b>
                      <span style={{ flex: 1 }}>{q.q}</span>
                      <small>{node.name}</small>
                    </button>
                    {onToggle && (
                      <label style={{ flex: "none", display: "flex", alignItems: "center", gap: ".3rem", fontSize: ".82rem", fontWeight: 700, cursor: "pointer", whiteSpace: "nowrap" }}>
                        <input type="checkbox" checked={known.has(q.id)} onChange={() => onToggle(q.id)} aria-label={`준비됨: ${q.q}`} />
                        준비됨
                      </label>
                    )}
                    <button
                      type="button"
                      onClick={() => go(path)}
                      title="분석 화면에서 보기"
                      aria-label={`분석 화면에서 보기: ${node.name}`}
                      style={arrow}
                    >
                      →
                    </button>
                  </div>
                  {isOpen && (
                    <div id={`qa-${q.id}`} style={{ background: "var(--paper)", borderRadius: "0 0 8px 8px", padding: ".2rem 1.2rem 1rem" }}>
                      <Detail
                        q={q} node={node} listed={listed} real={isExample() ? null : real}
                        askLater={(question) => {
                          go(path);
                          window.dispatchEvent(new CustomEvent(FILL_QUESTION, { detail: { question }, cancelable: true }));
                        }}
                      />
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </section>
  );
}
