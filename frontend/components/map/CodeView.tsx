"use client";

import { useEffect, useRef, useState } from "react";
import type { CodeBlock, CodeNote } from "@/lib/types";

export function CodeView({
  code,
  focus,
  onSelect,
}: {
  code: CodeBlock;
  /** 음성 설명이 가리키는 줄 */
  focus?: [number, number];
  onSelect: (note: CodeNote) => void;
}) {
  const [active, setActive] = useState(0);
  const note = code.notes[active];
  // 사용자가 직접 고르면 음성 설명의 강조보다 우선한다.
  const [dismissed, setDismissed] = useState<[number, number]>();
  const live = focus !== dismissed ? focus : undefined;
  const [from, to] = live ?? [note.from, note.to];
  // 음성 설명 중에는 오른쪽 해설도 강조한 줄을 따라간다.
  const shown = live ? code.notes.findIndex((x) => from >= x.from && to <= x.to) : active;
  const visible = code.notes[shown] ?? note;
  const pick = (i: number) => {
    setActive(i);
    setDismissed(focus);
  };
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => onSelect(visible), [visible, onSelect]);

  useEffect(() => {
    if (!focus) return;
    const t = setTimeout(
      () =>
        box.current?.querySelector('[data-on="true"]')?.scrollIntoView({
          // 좁은 화면은 아래쪽을 질문 패널이 가리므로 맨 위에 맞춘다.
          block: window.innerWidth <= 900 ? "start" : "center",
          behavior: "smooth",
        }),
      80
    );
    return () => clearTimeout(t);
  }, [focus]);

  return (
    <section className="code-view">
      <div className="code" ref={box} data-focus={!!live}>
        <div className="path">{code.path}</div>
        <pre>
          {code.source.split("\n").map((text, i) => {
            const n = code.startLine + i;
            const idx = code.notes.findIndex((x) => n >= x.from && n <= x.to);
            return (
              <div
                key={n}
                className="line"
                data-noted={idx >= 0}
                data-on={n >= from && n <= to}
                onClick={idx >= 0 ? () => pick(idx) : undefined}
              >
                <span className="no">{n}</span>
                <code>{text || " "}</code>
              </div>
            );
          })}
        </pre>
      </div>

      <ol className="notes">
        {code.notes.map((x, i) => (
          <li key={x.title}>
            <button aria-expanded={i === shown} onClick={() => pick(i)}>
              <span>{x.title}</span>
              <small>{x.from === x.to ? x.from + "행" : x.from + "–" + x.to + "행"}</small>
            </button>
            {i === shown && <p>{x.body}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}
