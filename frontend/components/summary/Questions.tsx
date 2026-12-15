"use client";
// 면접 준비 [면접 질문]. 윤성혜 담당. 질문을 누르면 답변과 설명이 펼쳐지고, 코드는 따로 있는 버튼으로 지도에서 본다
import { useEffect, useState } from "react";
import type { MapNode, Question } from "@/lib/types";
import { LEVEL_NAMES } from "../interview/levels";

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

const box = (bg: string) => ({ background: bg, borderRadius: 8, padding: ".6rem .8rem", marginTop: ".5rem" }) as const;
const label = { display: "block", fontSize: ".8rem" } as const;

export function Questions({
  nodes, known, go, focus,
}: { nodes: Found[]; known: Set<string>; go: (path: string[]) => void; focus: string | null }) {
  const [open, setOpen] = useState<Set<string>>(new Set());
  const groups = grouped(nodes);
  const total = groups.reduce((n, g) => n + g.items.length, 0);
  const ready = groups.reduce((n, g) => n + g.items.filter(({ q }) => known.has(q.id)).length, 0);

  // [선택 이유]에서 질문을 눌러 넘어오면 그 질문을 펼쳐 둔다
  useEffect(() => {
    if (focus) setOpen((s) => new Set(s).add(focus));
  }, [focus]);

  const toggle = (id: string) =>
    setOpen((s) => {
      const next = new Set(s);
      if (!next.delete(id)) next.add(id);
      return next;
    });

  return (
    <section>
      <h2>면접 질문 {total}개</h2>
      <p className="hint">
        {ready === total && total > 0 ? "모든 질문을 준비했습니다. " : ready > 0 ? `${ready}개 준비됨. ` : ""}
        질문을 누르면 답변과 설명이 펼쳐집니다. 코드는 &ldquo;분석 화면에서 보기&rdquo;로 확인하세요.
      </p>
      {groups.map((g, gi) => (
        <div key={g.title}>
          <h3 style={{ margin: "1rem 0 .4rem", fontSize: "1rem" }}>{gi + 1}. {g.title}</h3>
          <ul className="todo">
            {g.items.map(({ q, node, path }) => {
              const isOpen = open.has(q.id);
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
                      <small>{known.has(q.id) ? "준비됨, " : ""}{node.name}</small>
                    </button>
                    <button
                      type="button"
                      onClick={() => go(path)}
                      style={{ flex: "none", width: "auto", border: "2px solid var(--ink)", borderRadius: 8, padding: ".2rem .6rem", fontSize: ".82rem", fontWeight: 700, background: "var(--paper)", color: "var(--ink)" }}
                    >
                      분석 화면에서 보기 →
                    </button>
                  </div>
                  {isOpen && (
                    <div id={`qa-${q.id}`} style={{ background: "var(--paper)", borderRadius: "0 0 8px 8px", padding: ".1rem 1rem .9rem" }}>
                      <div style={box("var(--mark-soft)")}>
                        <b style={label}>이렇게 답해 보세요</b>
                        {q.strong}
                      </div>
                      <div style={box("var(--soft)")}>
                        <b style={label}>이렇게 답하면 아쉬워요</b>
                        &ldquo;{q.weak}&rdquo;
                      </div>
                      <div style={box("var(--soft)")}>
                        <b style={label}>설명: 이 질문이 나온 곳</b>
                        <b>{node.name}</b> ({node.tech}) · {node.summary}{node.pitch ? ` ${node.pitch}` : ""}
                      </div>
                      {q.followUp && (
                        <div style={box("var(--soft)")}>
                          <b style={label}>이어서 나올 질문</b>
                          {q.followUp}
                        </div>
                      )}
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
