"use client";

import { useState } from "react";
import { CodeView } from "./CodeView";
import type { CodeNote, MapNode } from "@/lib/types";

/** 기능 하나의 실행 순서. 단계를 고르면 같은 화면에서 코드가 바뀐다. */
export function FlowCode({
  feature,
  initial,
  onSelect,
}: {
  feature: MapNode;
  initial?: string;
  onSelect: (note: CodeNote) => void;
}) {
  const steps = feature.children ?? [];
  const [index, setIndex] = useState(() => Math.max(0, steps.findIndex((s) => s.id === initial)));
  const step = steps[index];
  if (!step) return null;
  const edge = (i: number) => feature.edges?.find((e) => e.from === steps[i].id && e.to === steps[i + 1]?.id);

  return (
    <section className="flow-code">
      <ol className="step-strip">
        {steps.map((s, i) => (
          <li key={s.id}>
            <button type="button" aria-current={i === index ? "step" : undefined} onClick={() => setIndex(i)}>
              <b>{i + 1}</b>
              <strong>{s.name}</strong>
              <small>{s.code?.path.split("/").pop()}</small>
            </button>
            {i < steps.length - 1 && (
              <span className="passes" data-guessed={edge(i)?.guessed}>
                {edge(i)?.label}
                {edge(i)?.guessed && <i title="코드에서 직접 호출을 확인하지 못했어요">추정</i>}
              </span>
            )}
          </li>
        ))}
      </ol>

      <p className="step-summary">{step.summary}</p>
      {step.code && <CodeView key={"code-" + step.id} code={step.code} onSelect={onSelect} />}

      <div className="step-move">
        <button type="button" disabled={index === 0} onClick={() => setIndex(index - 1)}>
          이전 단계
        </button>
        <span>
          {steps.length}단계 중 {index + 1}
        </span>
        <button type="button" disabled={index === steps.length - 1} onClick={() => setIndex(index + 1)}>
          다음 단계
        </button>
      </div>

      <details key={"say-" + step.id}>
        <summary>이 단계를 이렇게 설명하세요</summary>
        <p className="pitch">{step.pitch}</p>
        {step.why && (
          <dl>
            <dt>선택</dt>
            <dd>{step.why.choice}</dd>
            <dt>대안</dt>
            <dd>{step.why.alternative}</dd>
            <dt>한계</dt>
            <dd>{step.why.limit}</dd>
          </dl>
        )}
      </details>
    </section>
  );
}
