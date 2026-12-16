"use client";
// 면접을 마친 뒤 보는 결과. 윤성혜 담당
import type { Item } from "@/lib/mock/interview";
import type { Result } from "./Judged";
import { LEVEL_NAMES } from "./levels";
import { FLAT_SEMITONES, LOUD, RATE, type Level, type Summary } from "./coach";

const TONE = { good: "var(--good)", warn: "#b58a00", bad: "var(--bad)" } as const;

/** 화상 면접에서 잰 목소리·자세 요약. 참고용 */
function Coaching({ c }: { c: Summary }) {
  const cells = [
    { name: "말 빠르기", value: c.rate === null ? "—" : `분당 ${c.rate}음절`,
      judge: c.rate === null ? null : c.rate > RATE.fast ? ["bad", "조금 빨라요"] : c.rate < RATE.slow ? ["warn", "조금 느려요"] : ["good", "좋아요"] },
    { name: "목소리 크기", value: c.loud === null ? "—" : c.loud < LOUD.quiet ? "작음" : c.loud > LOUD.loud ? "큼" : "알맞음",
      judge: c.loud === null ? null : c.loud < LOUD.quiet ? ["warn", "조금 크게"] : c.loud > LOUD.loud ? ["warn", "조금 작게"] : ["good", "좋아요"] },
    { name: "억양 변화", value: c.spread === null ? "—" : c.spread < FLAT_SEMITONES ? "작음" : "알맞음",
      judge: c.spread === null ? null : c.spread < FLAT_SEMITONES ? ["warn", "단조로워요"] : ["good", "좋아요"] },
    { name: "화면 정면 유지", value: c.front === null ? "카메라 꺼짐" : `${Math.round(c.front * 100)}%`,
      judge: c.front === null ? null : c.front >= 0.7 ? ["good", "좋아요"] : ["warn", "가운데·정면으로"] },
  ] as const;
  return (
    <section className="iv-row" style={{ display: "block", padding: "1.3rem 1.4rem" }}>
      <h2 style={{ fontSize: "1.15rem", margin: 0 }}>말하기·자세 코칭</h2>
      <p style={{ color: "var(--muted)", fontSize: ".85rem", margin: ".25rem 0 .9rem" }}>
        화상 면접에서 내 브라우저가 잰 값이에요. 서버로 보내지 않았고, 참고용이에요.
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(9rem, 1fr))", gap: ".6rem" }}>
        {cells.map((x) => (
          <div key={x.name} style={{ border: "1px solid var(--line)", borderRadius: 12, padding: ".7rem .8rem" }}>
            <small style={{ color: "var(--muted)" }}>{x.name}</small>
            <b style={{ display: "block", fontSize: "1.2rem", margin: ".15rem 0" }}>{x.value}</b>
            {x.judge && <small style={{ fontWeight: 700, color: TONE[x.judge[0] as Level] }}>{x.judge[1]}</small>}
          </div>
        ))}
      </div>
      {c.rates.length > 1 && (
        <p style={{ color: "var(--muted)", fontSize: ".82rem", margin: ".6rem 0 0" }}>
          질문별 말 빠르기(분당 음절): {c.rates.map(([n, v]) => `${n}번 ${v}`).join(" · ")} · 알맞은 범위 {RATE.slow}~{RATE.fast}
        </p>
      )}
      {c.notes.length > 0 && (
        <ul style={{ listStyle: "none", margin: ".9rem 0 0", padding: 0 }}>
          {c.notes.map((n) => (
            <li key={n.bold} style={{ display: "flex", gap: ".6rem", padding: ".55rem 0", borderTop: "1px solid var(--line)", lineHeight: 1.5 }}>
              <span aria-hidden="true" style={{ flex: "none", width: ".5rem", height: ".5rem", borderRadius: "50%", marginTop: ".5rem", background: TONE[n.level] }} />
              <span><b>{n.bold}</b> {n.text}</span>
            </li>
          ))}
        </ul>
      )}
      <small style={{ display: "block", color: "var(--muted)", marginTop: ".6rem" }}>조명, 마이크, 카메라 위치에 따라 값이 달라질 수 있어요.</small>
    </section>
  );
}

export function Report({
  asked, results, go, again, noted, keep, notes, coaching = null,
}: {
  asked: Item[]; results: Result[]; go: (path: string[]) => void; again: () => void;
  /** 오답노트에 담긴 질문 id */
  noted: string[];
  keep: (index: number, on: boolean) => void;
  /** 면접 준비의 [오답노트]로 가기 */
  notes: () => void;
  /** 화상 면접의 목소리·자세 요약. 채팅 면접이거나 잰 값이 없으면 null */
  coaching?: Summary | null;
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
      {coaching && <Coaching c={coaching} />}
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
