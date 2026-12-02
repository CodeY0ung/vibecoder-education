"use client";

import { useCallback, useEffect, useState } from "react";
import { allNodes, trail } from "@/lib/data";
import { Start } from "./Start";
import { Diagram } from "./Diagram";
import { CodeView } from "./CodeView";
import { Questions } from "./Questions";
import { Summary } from "./Summary";
import { Assistant } from "./Assistant";
import { Interview } from "./Interview";
import { replayTour } from "./Tour";
import type { Step } from "@/lib/answers";
import type { CodeNote } from "@/lib/types";

const KEY = "vibe-known";
const LEVELS = ["전체 구조", "영역", "기능과 코드"];

const mapHash = (path: string[]) => "#/map" + (path.length ? "/" + path.join("/") : "");

export function App() {
  const [hash, setHash] = useState("");
  const [known, setKnown] = useState<Set<string>>(new Set());
  const [asking, setAsking] = useState(false);
  const [step, setStep] = useState<Step | null>(null);
  const [picked, setPicked] = useState<CodeNote | null>(null);
  // 한 번 연 면접은 코드를 보고 돌아와도 이어지도록 계속 둔다.
  const [interviewed, setInterviewed] = useState(false);
  useEffect(() => {
    if (hash === "#/interview") setInterviewed(true);
  }, [hash]);

  useEffect(() => {
    const sync = () => {
      setHash(window.location.hash);
      window.scrollTo(0, 0);
    };
    sync();
    window.addEventListener("hashchange", sync);
    try {
      setKnown(new Set(JSON.parse(localStorage.getItem(KEY) ?? "[]")));
    } catch {
      /* 저장된 값이 깨졌으면 빈 상태로 시작 */
    }
    return () => window.removeEventListener("hashchange", sync);
  }, []);

  const toggle = useCallback((id: string) => {
    setKnown((prev) => {
      const next = new Set(prev);
      if (!next.delete(id)) next.add(id);
      localStorage.setItem(KEY, JSON.stringify([...next]));
      return next;
    });
  }, []);

  const go = useCallback((path: string[]) => {
    window.location.hash = mapHash(path);
  }, []);
  const start = useCallback(() => go([]), [go]);

  const [, view, ...ids] = hash.split("/");
  if (view !== "map" && view !== "summary" && view !== "interview") return <Start onDone={start} />;
  const interviewing = view === "interview";

  const nodes = trail(view === "map" ? ids : []);
  const node = nodes[nodes.length - 1];
  const path = nodes.slice(1).map((n) => n.id);
  const depth = path.length;
  const total = allNodes().flatMap((n) => n.node.questions).length;
  // 음성 설명의 강조는 해당 화면에 있을 때만 적용한다.
  const focus = view === "map" && step?.path.join("/") === path.join("/") ? step : null;
  const context = { path, note: view === "map" && node.code ? picked : null };

  return (
    <div className="shell" data-depth={view === "map" ? depth : 0} data-asking={asking && !interviewing}>
      <header>
        <a className="brand" href="#">설명할 수 있게</a>
        <nav>
          <a href={mapHash([])} aria-current={view === "map" ? "page" : undefined}>지도</a>
          <a href="#/interview" aria-current={interviewing ? "page" : undefined}>면접관 모드</a>
          <a href="#/summary" aria-current={view === "summary" ? "page" : undefined}>면접 전 요약</a>
        </nav>
        <button className="replay-tour" onClick={replayTour}>튜토리얼</button>
        <span className="score">
          {total}개 중 <b>{known.size}</b>개 준비됨
        </span>
      </header>

      {(interviewed || interviewing) && (
        <div hidden={!interviewing}>
          <Interview active={interviewing} go={go} />
        </div>
      )}

      {interviewing ? null : view === "summary" ? (
        <Summary known={known} go={go} />
      ) : (
        <div className="layout">
          <aside className="gauge" aria-label="현재 깊이">
            <ol>
              {LEVELS.map((label, i) => (
                <li key={label} data-state={i === depth ? "now" : i < depth ? "past" : "below"}>
                  {i < depth ? (
                    <a href={mapHash(path.slice(0, i))}>
                      <small>{label}</small>
                      {nodes[i].name}
                    </a>
                  ) : (
                    <span>
                      <small>{label}</small>
                      {i === depth ? node.name : "아직 안 내려감"}
                    </span>
                  )}
                </li>
              ))}
            </ol>
          </aside>

          <main key={node.id}>
            <div className="title">
              {depth > 0 && (
                <a className="up" href={mapHash(path.slice(0, -1))}>
                  한 단계 위로: {nodes[depth - 1].name}
                </a>
              )}
              <h1>{node.name}</h1>
              <p className="tech">{node.tech}</p>
              <p>{node.summary}</p>
            </div>

            {node.children && (
              <>
                <p className="hint">블록을 누르면 한 단계 더 들어갑니다.</p>
                <Diagram node={node} known={known} focus={focus?.block} onOpen={(id) => go([...path, id])} />
              </>
            )}
            {node.code && <CodeView code={node.code} focus={focus?.lines} onSelect={setPicked} />}

            <section className="explain" data-spot={focus?.spot === "explain"}>
              <h2>이렇게 설명하세요</h2>
              <p className="pitch">{node.pitch}</p>
              {node.why && (
                <dl>
                  <dt>선택</dt>
                  <dd>{node.why.choice}</dd>
                  <dt>대안</dt>
                  <dd>{node.why.alternative}</dd>
                  <dt>한계</dt>
                  <dd>{node.why.limit}</dd>
                </dl>
              )}
            </section>

            <Questions items={node.questions} known={known} toggle={toggle} />
          </main>
        </div>
      )}

      {/* 면접 중에는 답이 보이지 않도록 질문 도우미를 숨긴다. */}
      {!interviewing && <Assistant open={asking} setOpen={setAsking} context={context} onStep={setStep} />}
    </div>
  );
}
