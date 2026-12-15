"use client";

import { useState } from "react";
import type { Question } from "@/lib/types";

// 면접 질문은 분석 때 만들어 면접 화면(4번)에 넘기고, 지도 화면에는 보이지 않는다 (2026-12-15)
export const SHOW_ON_MAP = false;

export function Questions({
  items,
  known,
  toggle,
}: {
  items: Question[];
  known: Set<string>;
  toggle: (id: string) => void;
}) {
  const [open, setOpen] = useState<string | null>(null);

  return (
    <section className="questions">
      <h2>면접관이 물어볼 질문</h2>
      <p className="hint">먼저 소리 내어 답해 본 다음 답변을 확인하세요.</p>
      <ul>
        {items.map((q) => (
          <li key={q.id} data-known={known.has(q.id)}>
            <h3>{q.q}</h3>
            <button className="ghost" aria-expanded={open === q.id} onClick={() => setOpen(open === q.id ? null : q.id)}>
              {open === q.id ? "답변 접기" : "답변 보기"}
            </button>
            {open === q.id && (
              <div className="answer">
                <div className="weak">
                  <b>아쉬운 답변</b>
                  <p>{q.weak}</p>
                </div>
                <div className="strong">
                  <b>납득되는 답변</b>
                  <p>{q.strong}</p>
                </div>
                {q.followUp && (
                  <p className="follow">
                    <b>이어지는 질문</b> {q.followUp}
                  </p>
                )}
              </div>
            )}
            <label className="check">
              <input type="checkbox" checked={known.has(q.id)} onChange={() => toggle(q.id)} />내 말로 설명할 수 있어요
            </label>
          </li>
        ))}
      </ul>
    </section>
  );
}
