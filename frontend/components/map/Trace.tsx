"use client";

import { useState } from "react";
import { CodeView } from "./CodeView";
import { sideOf, SIDE_NAMES } from "./sides";
import type { CodeNote, MapNode, Side } from "@/lib/types";

const COLUMN: Record<Side, number> = { client: 1, server: 2, store: 3 };

type Row =
  | { kind: "step"; side: Side; index: number }
  | { kind: "end"; side: Side; text: string }
  | { kind: "cross"; from: Side; to: Side; label: string }
  | { kind: "failure" };

/** 기능 하나에서 데이터가 움직이는 길. 왼쪽은 화면·서버·저장소 칸에 놓은 단계, 오른쪽은 고른 단계의 데이터와 코드. */
export function Trace({ feature, onSelect }: { feature: MapNode; onSelect: (note: CodeNote) => void }) {
  const steps = feature.children ?? [];
  const [index, setIndex] = useState(0);
  const step = steps[index];
  if (!step) return null;
  const at = (id: string) => steps.findIndex((s) => s.id === id);
  // 성공 흐름과 실패 흐름은 번호를 따로 매긴다
  const failed = new Set(feature.segments?.filter((g) => g.failure).flatMap((g) => g.steps));
  const path = steps.filter((s) => failed.has(s.id) === failed.has(step.id));
  const place = path.indexOf(step);
  const number = (s: MapNode) => steps.filter((x) => failed.has(x.id) === failed.has(s.id)).indexOf(s) + 1;
  const label = (s: MapNode) => (failed.has(s.id) ? "실패 " : "") + number(s);
  const guessed = (id: string) => feature.edges?.some((e) => e.to === id && e.guessed);
  const file = (s: MapNode) => s.code?.path.split("/").pop();
  const rows = layout(feature, steps, at);

  return (
    <section className="trace lanes-trace">
      <nav className="lanes" aria-label="데이터가 움직이는 순서">
        <div className="lane-heads" aria-hidden>
          {(["client", "server", "store"] as Side[]).map((s) => (
            <span key={s}>{SIDE_NAMES[s]}</span>
          ))}
        </div>
        <ol>
          {rows.map((row, n) => {
            if (row.kind === "failure") {
              return (
                <li key={n} className="lane-failure">
                  실패했을 때
                </li>
              );
            }
            if (row.kind === "cross") {
              const [a, b] = [COLUMN[row.from], COLUMN[row.to]];
              return (
                <li key={n} className="lane-cross" data-back={b < a}>
                  <span style={{ gridColumn: `${Math.min(a, b)} / ${Math.max(a, b) + 1}` }}>
                    <small>{row.label}</small>
                  </span>
                </li>
              );
            }
            if (row.kind === "end") {
              return (
                <li key={n} className="lane-end">
                  <span style={{ gridColumn: COLUMN[row.side] }}>{row.text}</span>
                </li>
              );
            }
            const s = steps[row.index];
            return (
              <li key={n} className="lane-step">
                <button
                  type="button"
                  style={{ gridColumn: COLUMN[row.side] }}
                  aria-current={row.index === index ? "step" : undefined}
                  data-failure={failed.has(s.id)}
                  onClick={() => setIndex(row.index)}
                >
                  <b>{label(s)}</b>
                  <span>
                    {s.name}
                    <small>{file(s)}</small>
                  </span>
                  {guessed(s.id) && <i title="앞 단계에서 이어지는 호출을 코드에서 직접 확인하지 못했어요">추정</i>}
                </button>
              </li>
            );
          })}
        </ol>
      </nav>

      <div className="trace-step">
        <h2>
          {label(step)}. {step.name}
          <small className="lane-tag">{SIDE_NAMES[sideOf(step)]}</small>
        </h2>
        {step.io && (
          <dl className="io">
            <dt>받음</dt>
            <dd>{step.io.receives}</dd>
            <dt>처리</dt>
            <dd>{step.summary}</dd>
            <dt>넘김</dt>
            <dd>{step.io.passes}</dd>
            {step.io.branches.length > 0 && (
              <>
                <dt>갈림길</dt>
                <dd>
                  {step.io.branches.map((b) => (
                    <p key={b}>{b}</p>
                  ))}
                </dd>
              </>
            )}
          </dl>
        )}
        {step.code && <CodeView key={"code-" + step.id} code={step.code} onSelect={onSelect} />}
        <div className="step-move">
          <button type="button" disabled={place === 0} onClick={() => setIndex(at(path[place - 1].id))}>
            이전 단계
          </button>
          <span>
            {failed.has(step.id) ? "실패 흐름" : "흐름"} {path.length}단계 중 {place + 1}
          </span>
          <button type="button" disabled={place === path.length - 1} onClick={() => setIndex(at(path[place + 1].id))}>
            다음 단계
          </button>
        </div>
      </div>
    </section>
  );
}

/** 구간마다 출발한 곳, 단계, 도착한 곳을 차례로 놓고, 칸이 바뀌는 곳에 무엇이 넘어가는지 적는다. */
function layout(feature: MapNode, steps: MapNode[], at: (id: string) => number): Row[] {
  const rows: Row[] = [];
  let last: { side: Side; passes: string } | null = null;
  let lastEnd = "";
  // 칸을 넘는 화살표에는 받는 단계가 받는 것을 적는다. 받는 쪽이 단계가 아니면 보낸 단계가 넘기는 것
  const push = (side: Side, row: Row) => {
    if (last && last.side !== side) {
      const label = row.kind === "step" ? steps[row.index].io?.receives ?? last.passes : last.passes;
      rows.push({ kind: "cross", from: last.side, to: side, label });
    }
    rows.push(row);
  };
  (feature.segments ?? []).forEach((g, n, all) => {
    const inside = g.steps.map(at).filter((i) => i >= 0);
    if (!inside.length) return;
    if (g.failure && !all[n - 1]?.failure) {
      rows.push({ kind: "failure" });
      last = null;
      lastEnd = "";
    }
    const first = steps[inside[0]];
    const end = steps[inside[inside.length - 1]];
    // 앞 구간이 도착한 곳에서 다시 출발하면 한 번만 적는다
    if (g.from !== lastEnd) {
      const side = g.fromSide ?? sideOf(first);
      push(side, { kind: "end", side, text: g.from });
      last = { side, passes: "" };
    }
    for (const i of inside) {
      const side = sideOf(steps[i]);
      push(side, { kind: "step", side, index: i });
      last = { side, passes: steps[i].io?.passes ?? "" };
    }
    const side = g.toSide ?? sideOf(end);
    push(side, { kind: "end", side, text: g.to });
    last = { side, passes: "" };
    lastEnd = g.to;
  });
  return rows;
}
