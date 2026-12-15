import { useEffect, useState } from "react";
import { allNodes, project } from "@/lib/mock/data";
import { Decisions } from "./Decisions";
import { Intro } from "./Intro";

// 면접 준비는 지도 위쪽 버튼(구조 · ERD · 흐름)과 같은 모양의 버튼으로 한 부분씩 보여 준다
const PARTS = [
  { key: "intro", name: "소개" },
  { key: "why", name: "선택 이유" },
  { key: "questions", name: "면접 질문" },
] as const;
type Part = (typeof PARTS)[number]["key"];
// 지도나 면접관 모드에 다녀와도 마지막으로 본 부분을 연다. 새로고침하면 소개부터
let lastPart: Part = "intro";

export function Summary({ known, go }: { known: Set<string>; go: (path: string[]) => void }) {
  const nodes = allNodes();
  const questions = nodes.flatMap(({ node, path }) => node.questions.map((q) => ({ q, path, where: node.name })));
  const ready = questions.filter(({ q }) => known.has(q.id)).length;
  const decisions = nodes.filter(({ node }) => node.why);
  const [part, setPart] = useState<Part>(lastPart);
  const at = PARTS.findIndex((p) => p.key === part);
  const open = (next: Part) => {
    lastPart = next;
    setPart(next);
    window.scrollTo({ top: 0 });
  };
  // [선택 이유]의 "이어서 나올 수 있는 질문"을 누르면 [면접 질문]에서 그 질문을 가운데로 보여 주고 잠깐 표시한다
  const [focus, setFocus] = useState<string | null>(null);
  const ask = (id: string) => {
    lastPart = "questions";
    setPart("questions");
    setFocus(id);
  };
  useEffect(() => {
    if (!focus || part !== "questions") return;
    document.getElementById(`q-${focus}`)?.scrollIntoView({ block: "center" });
    const timer = setTimeout(() => setFocus(null), 2500);
    return () => clearTimeout(timer);
  }, [focus, part]);
  const prev = PARTS[at - 1];
  const next = PARTS[at + 1];

  return (
    <article className="summary">
      <nav className="view-tabs" aria-label="면접 준비 부분 바꾸기">
        {PARTS.map((p) => (
          <a
            key={p.key}
            href="#/summary"
            role="button"
            aria-current={p.key === part ? "true" : undefined}
            onClick={(e) => { e.preventDefault(); open(p.key); }}
          >
            {p.name}
          </a>
        ))}
      </nav>
      <h1>면접 준비</h1>

      {part === "intro" && <Intro project={project} />}

      {part === "why" && <Decisions decisions={decisions} go={go} ask={ask} />}

      {part === "questions" && (
        <section>
          <h2>면접 질문 {questions.length}개</h2>
          <p className="hint">
            {ready === questions.length
              ? "모든 질문을 준비했습니다. 이제 소리 내어 한 번 더 답해 보세요."
              : `${ready}개 준비됨. 누르면 그 질문이 있는 화면으로 갑니다.`}
          </p>
          <ul className="todo">
            {questions.map(({ q, path, where }) => (
              <li
                key={q.id}
                id={`q-${q.id}`}
                data-ready={known.has(q.id)}
                style={focus === q.id ? { outline: "3px solid var(--mark-line)", borderRadius: 8, transition: "outline-color .3s" } : undefined}
              >
                <button type="button" onClick={() => go(path)} style={focus === q.id ? { background: "var(--mark-soft)" } : undefined}>
                  <span>{q.q}</span>
                  <small>{known.has(q.id) ? "준비됨, " : ""}{where}</small>
                </button>
              </li>
            ))}
          </ul>
          <p className="hint" style={{ marginTop: "1rem" }}>위쪽 메뉴에 &ldquo;면접관 모드&rdquo;가 있으면 눌러서 소리 내어 연습해 보세요.</p>
        </section>
      )}

      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", borderTop: "1px solid var(--line)", paddingTop: "1rem" }}>
        {prev ? <button type="button" onClick={() => open(prev.key)}>← 이전: {prev.name}</button> : <span />}
        {next && <button type="button" className="primary" onClick={() => open(next.key)}>다음: {next.name} →</button>}
      </div>
    </article>
  );
}
