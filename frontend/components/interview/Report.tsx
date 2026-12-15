"use client";
// 면접을 마친 뒤 보는 결과. 윤성혜 담당
import type { Item } from "@/lib/mock/interview";
import type { Result } from "./Judged";
import { LEVEL_NAMES } from "./levels";

export function Report({
  asked, results, go, again, noted, keep, notes,
}: {
  asked: Item[]; results: Result[]; go: (path: string[]) => void; again: () => void;
  /** 오답노트에 담긴 질문 id */
  noted: string[];
  keep: (index: number, on: boolean) => void;
  /** 면접 준비의 [오답노트]로 가기 */
  notes: () => void;
}) {
  const missed = asked.filter((x, i) => results[i]?.hit.some((h) => !h) && noted.includes(x.q.id)).length;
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
      <div className="iv-row" style={{ background: "var(--mark-soft)", borderColor: "var(--mark-line)" }}>
        <div style={{ flex: 1, minWidth: "16rem" }}>
          <b>{missed ? `놓친 질문 ${missed}개를 오답노트에 담았어요` : noted.length ? `오답노트에 ${noted.length}개를 담았어요` : "이번에는 놓친 질문이 없어요"}</b>
          <p style={{ color: "var(--muted)", fontSize: ".88rem", marginTop: ".2rem" }}>
            위쪽 메뉴의 오답노트에서 다시 보고, 그 질문만 다시 연습할 수 있어요. 이 브라우저에만 저장해요.
          </p>
        </div>
        <button className="iv-go" onClick={notes}>오답노트 보기 →</button>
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
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
                <button className="link" style={{ fontSize: ".88rem" }} onClick={() => go(x.path)}>{x.where} 화면에서 다시 보기</button>
                <label style={{ display: "flex", gap: ".4rem", alignItems: "center", fontSize: ".88rem", fontWeight: 600, cursor: "pointer" }}>
                  <input type="checkbox" checked={noted.includes(x.q.id)} onChange={(e) => keep(i, e.target.checked)} style={{ width: 18, height: 18, accentColor: "var(--ink)" }} />
                  {noted.includes(x.q.id) ? "오답노트에 담음" : "오답노트에 담기"}
                </label>
              </div>
            </li>
          );
        })}
      </ol>
      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button className="iv-go" onClick={again}>다시 면접 보기</button>
      </div>
    </div>
  );
}
