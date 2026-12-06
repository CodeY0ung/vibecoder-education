import type { Visual } from "@/lib/mock/answers";

export function VisualView({ v }: { v: Visual }) {
  if (v.kind === "sequence") {
    const col = (i: number) => ((i + 0.5) / v.actors.length) * 100;
    return (
      <figure className="visual seq" aria-label="요청 순서 그림">
        <div className="actors">
          {v.actors.map((a) => (
            <b key={a}>{a}</b>
          ))}
        </div>
        <ol>
          {v.messages.map((m, i) => {
            const a = col(m.from);
            const b = col(m.to);
            return (
              <li key={i + m.text} data-tone={m.tone}>
                <span>
                  {i + 1}. {m.text}
                </span>
                <i data-dir={b > a ? "right" : "left"} style={{ left: Math.min(a, b) + "%", width: Math.abs(b - a) + "%" }} />
              </li>
            );
          })}
        </ol>
      </figure>
    );
  }

  if (v.kind === "compare") {
    const max = Math.max(...v.rows.map((r) => r.value));
    return (
      <figure className="visual compare" aria-label="쿼리 횟수 비교">
        {v.rows.map((r) => (
          <div key={r.label} data-tone={r.tone}>
            <span>
              {r.label}: 쿼리 {r.value}
              {v.unit}
            </span>
            <i style={{ width: Math.max((r.value / max) * 100, 4) + "%" }} />
          </div>
        ))}
      </figure>
    );
  }

  return (
    <figure className="visual flow" aria-label="순서 그림">
      <ol>
        {v.items.map((t, i) => (
          <li key={t} data-state={i === v.active ? "now" : i < v.active ? "past" : "next"}>
            {t}
          </li>
        ))}
      </ol>
    </figure>
  );
}
