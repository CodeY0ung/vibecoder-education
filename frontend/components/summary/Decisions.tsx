"use client";
// 면접 준비의 선택 이유. 윤성혜 담당. 분석 결과(why, pitch, questions)를 그대로 읽고 형식은 바꾸지 않는다
import { useState } from "react";
import type { MapNode } from "@/lib/types";
import { Alternatives } from "./Alternatives";
import { chosenLine, end, firstSentence, isSentence, methodName, otherLine } from "./why";

type Found = { node: MapNode; path: string[] };

const muted = { color: "var(--muted)", fontSize: ".85rem" } as const;

/** 세 답을 한 번에 말하는 예시. AI를 부르지 않고 분석 결과를 이어 붙인다 */
export function spoken(node: MapNode): string {
  const why = node.why!;
  const named = !isSentence(why.choice);
  return [
    `${node.name}에서는 ${chosenLine(why)}`,
    // 짧은 이름일 때만 소개의 첫 문장으로 이유를 채운다
    named && node.pitch?.trim() ? end(firstSentence(node.pitch)) : "",
    otherLine(why.alternative),
    `다만 ${end(why.limit)}`,
  ].filter(Boolean).join(" ");
}

const ASKS = [
  { q: "① 왜 이걸 골랐나요?", hint: "고른 방법과 이유" },
  { q: "② 다른 방법은요?", hint: "마우스를 올리면 비교" },
  { q: "③ 단점은요?", hint: "내가 먼저 말할 약점" },
];

/** 이어서 나올 수 있는 질문 하나. 누르면 [면접 질문]에서 그 질문을 보여 준다 */
function FollowUp({ text, onClick }: { text: string; onClick: () => void }) {
  const [on, setOn] = useState(false);
  return (
    <li style={{ marginBottom: ".3rem" }}>
      <button
        type="button"
        onClick={onClick}
        onMouseEnter={() => setOn(true)}
        onMouseLeave={() => setOn(false)}
        onFocus={() => setOn(true)}
        onBlur={() => setOn(false)}
        style={{
          width: "100%", display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", textAlign: "left",
          border: 0, borderLeft: "4px solid var(--ink)", borderRadius: 6, padding: ".35rem .7rem", font: "inherit", color: "var(--ink)", cursor: "pointer",
          background: on ? "var(--mark-soft)" : "var(--soft)",
        }}
      >
        <span>{text}</span>
        <small style={{ fontWeight: 700, whiteSpace: "nowrap", visibility: on ? "visible" : "hidden" }}>면접 질문에서 보기 →</small>
      </button>
    </li>
  );
}

export function Decisions({ decisions, go, ask }: { decisions: Found[]; go: (path: string[]) => void; ask: (id: string) => void }) {
  return (
    <section>
      <h2>선택 이유 {decisions.length}개</h2>
      <div style={{ background: "var(--paper)", borderLeft: "5px solid var(--mark-line)", borderRadius: 8, padding: ".8rem 1rem", margin: ".6rem 0 1.2rem" }}>
        <p><b>왜 준비하나요?</b> 면접관은 기술 하나를 두고 세 번 이어서 묻습니다.</p>
        <ol style={{ margin: ".3rem 0 .3rem 1.2rem", listStyle: "decimal" }}>
          <li>&ldquo;왜 이걸 골랐나요?&rdquo;</li>
          <li>&ldquo;다른 방법은 없었나요?&rdquo;</li>
          <li>&ldquo;단점은 없나요?&rdquo;</li>
        </ol>
        <p>아래 카드는 이 세 질문에 대한 내 프로젝트의 답입니다. 셋 다 막힘없이 말할 수 있으면 &ldquo;그냥 쓴 게 아니라 이해하고 골랐다&rdquo;는 인상을 줍니다.</p>
      </div>
      {decisions.length === 0 && <p style={muted}>분석 결과에 선택 이유가 있는 기능이 없습니다.</p>}
      {decisions.map(({ node, path }) => {
        const why = node.why!;
        const answers = [
          isSentence(why.choice)
            ? <>{methodName(why) && <><b>{methodName(why)}</b> 방식을 썼습니다. </>}{end(why.choice)}</>
            : <><b>{why.choice}</b> 방식을 썼습니다.{node.pitch?.trim() ? ` ${end(firstSentence(node.pitch))}` : ""}</>,
          <Alternatives key="alt" node={node} />,
          why.limit,
        ];
        return (
          <article key={node.id} className="decision" style={{ background: "var(--paper)", borderRadius: 12, padding: "1.1rem 1.3rem", marginBottom: "1rem" }}>
            <h3>{methodName(why) ? `${node.name} · ${methodName(why)}` : node.name}</h3>
            <p style={{ ...muted, margin: ".2rem 0 .8rem" }}>이 기능이 하는 일: {node.summary}</p>
            <dl style={{ display: "grid", gridTemplateColumns: "minmax(8rem, 10rem) 1fr", gap: ".6rem 1rem", marginTop: 0 }}>
              {ASKS.map((a, i) => (
                <div key={a.q} style={{ display: "contents" }}>
                  <dt>{a.q}<small style={{ display: "block", fontWeight: 400, color: "var(--muted)" }}>{a.hint}</small></dt>
                  <dd>{answers[i]}</dd>
                </div>
              ))}
            </dl>
            <div style={{ marginTop: "1rem", background: "var(--mark-soft)", borderRadius: 8, padding: ".7rem .9rem" }}>
              <b style={{ display: "block", fontSize: ".85rem" }}>면접에서 이렇게 이어 말해 보세요 (예시)</b>
              {spoken(node)}
            </div>
            {node.questions.length > 0 && (
              <div style={{ marginTop: ".9rem" }}>
                <b style={{ display: "block", fontSize: ".85rem", marginBottom: ".3rem" }}>이어서 나올 수 있는 질문</b>
                <ul>
                  {node.questions.map((q) => <FollowUp key={q.id} text={q.q} onClick={() => ask(q.id)} />)}
                </ul>
              </div>
            )}
            <div style={{ display: "flex", justifyContent: "flex-end", marginTop: ".8rem" }}>
              <button type="button" onClick={() => go(path)} style={{ border: "2px solid var(--ink)", borderRadius: 8, padding: ".35rem .8rem", background: "var(--paper)", color: "var(--ink)", font: "inherit", fontSize: ".88rem", fontWeight: 700, cursor: "pointer" }}>지도에서 코드 보기 →</button>
            </div>
          </article>
        );
      })}
    </section>
  );
}
