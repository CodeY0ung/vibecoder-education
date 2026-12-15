"use client";
// 면접을 마친 뒤 보는 결과. 윤성혜 담당
import type { Item } from "@/lib/mock/interview";
import type { Result } from "./Judged";
import { LEVEL_NAMES } from "./levels";

export function Report({ asked, results, go, again }: { asked: Item[]; results: Result[]; go: (path: string[]) => void; again: () => void }) {
  const total = asked.reduce((n, x) => n + x.points.length, 0);
  const got = results.reduce((n, r) => n + (r?.hit.filter(Boolean).length ?? 0), 0);
  return (
    <div className="iv-report">
      <span className="iv-chip">면접 결과</span>
      <div className="iv-score">
        <div>
          <big>
            {got}
            <span style={{ fontSize: "1.3rem", color: "var(--muted)" }}> / {total}</span>
          </big>
          <p style={{ color: "var(--muted)", fontSize: ".9rem", marginTop: ".3rem" }}>짚은 핵심</p>
        </div>
        <div className="iv-meter" role="img" aria-label={"핵심 " + total + "개 중 " + got + "개"}>
          <i style={{ width: total ? (got / total) * 100 + "%" : 0 }} />
        </div>
      </div>
      <ol className="iv-res">
        {asked.map((x, i) => {
          const r = results[i];
          if (!r) return null;
          const before = r.first.filter(Boolean).length;
          const after = r.hit.filter(Boolean).length;
          const lacks = x.points.filter((_, j) => !r.hit[j]);
          return (
            <li key={x.q.id} data-full={lacks.length === 0} style={{ borderLeft: "4px solid " + (lacks.length ? "var(--bad)" : "var(--good)") }}>
              <div className="iv-meta">
                <span>질문 {i + 1}</span>
                {x.q.level && <span className="iv-level">{LEVEL_NAMES[x.q.level]}</span>}
                <b style={{ color: "var(--ink)" }}>{x.points.length}개 중 {after}개</b>
                {after > before && <span>꼬리 질문 전에는 {before}개</span>}
              </div>
              <h3>{x.q.q}</h3>
              {lacks.length > 0 && (
                <p className="lacks" style={{ fontSize: ".9rem" }}>
                  빠진 핵심: {lacks.map((p) => p.label + (r.verdicts?.[x.points.indexOf(p)] === "mentioned" ? " (언급만 함)" : "")).join(", ")}
                </p>
              )}
              <button className="link" style={{ justifySelf: "start", fontSize: ".88rem" }} onClick={() => go(x.path)}>{x.where} 화면에서 다시 보기</button>
            </li>
          );
        })}
      </ol>
      <div>
        <button className="iv-go" onClick={again}>다시 면접 보기</button>
      </div>
    </div>
  );
}
