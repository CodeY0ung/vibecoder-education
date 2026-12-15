import { useEffect, useState } from "react";
import { allNodes, project } from "@/lib/mock/data";
import { Decisions } from "./Decisions";
import { Intro } from "./Intro";
import { Questions } from "./Questions";
import type { InterviewItem } from "@/lib/types";

// 면접 준비는 지도 위쪽 버튼(구조 · ERD · 흐름)과 같은 모양의 버튼으로 한 부분씩 보여 준다
const PARTS = [
  { key: "intro", name: "소개" },
  { key: "why", name: "선택 이유" },
  { key: "questions", name: "면접 질문" },
] as const;
type Part = (typeof PARTS)[number]["key"];
// 지도나 면접관 모드에 다녀와도 마지막으로 본 부분을 연다. 새로고침하면 소개부터
let lastPart: Part = "intro";

export function Summary({
  known, onToggle, go, canInterview = false, interview = null,
}: {
  known: Set<string>;
  /** 질문의 "준비됨" 표시를 켜고 끈다 */
  onToggle?: (id: string) => void;
  go: (path: string[]) => void; canInterview?: boolean; interview?: InterviewItem[] | null;
}) {
  const nodes = allNodes();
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

      {part === "questions" && <Questions nodes={nodes} known={known} onToggle={onToggle} go={go} focus={focus} real={interview} />}

      <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", borderTop: "1px solid var(--line)", paddingTop: "1rem" }}>
        {prev ? <button type="button" onClick={() => open(prev.key)}>← 이전: {prev.name}</button> : <span />}
        {next ? (
          <button type="button" className="primary" onClick={() => open(next.key)}>다음: {next.name} →</button>
        ) : canInterview && (
          <button type="button" className="primary" onClick={() => { window.location.hash = "#/interview"; }}>다음: 면접관 모드 →</button>
        )}
      </div>
    </article>
  );
}
