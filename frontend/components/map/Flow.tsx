"use client";

import { useState } from "react";
import type { Flow as FlowData } from "@/lib/types";

const KIND = { action: "사용자 동작", function: "함수", data: "데이터", screen: "화면" };

export function Flow({ flows, go }: { flows: FlowData[]; go: (path: string[]) => void }) {
  const [index, setIndex] = useState(0);
  const flow = flows[index];
  if (!flow) return <p className="empty-note">핵심 흐름을 찾지 못했어요.</p>;

  return (
    <section className="flow-view" aria-label="핵심 실행 흐름">
      {flows.length > 1 && (
        <div className="modes" role="group" aria-label="흐름 고르기">
          {flows.map((f, i) => (
            <button key={f.name} type="button" aria-pressed={i === index} onClick={() => setIndex(i)}>
              {f.name}
            </button>
          ))}
        </div>
      )}
      <ol className="flow-steps">
        {flow.steps.map((s, i) => (
          <li key={i} data-kind={s.kind}>
            <small>{KIND[s.kind]}</small>
            <strong>{s.title}</strong>
            <p>{s.detail}</p>
            {s.path && (
              <button type="button" className="link" onClick={() => go(s.path!)}>
                코드 보기
              </button>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}
