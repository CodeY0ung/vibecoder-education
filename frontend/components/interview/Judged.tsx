"use client";
// 답변 하나의 판정 카드. 화상 면접과 채팅 면접이 함께 쓴다. 윤성혜 담당
import { Thumbs } from "../feedback/Thumbs";
import type { Item } from "@/lib/mock/interview";
import type { Evidence, Verdict } from "@/lib/types";

// reasons: 서버가 판정한 이유. next: 서버가 고른 꼬리 질문
// fallback: 서버가 답하지 못해 낱말로 판정함. followed: 꼬리 질문에 답함
// 판정 근거: verdicts·quotes·evidence는 서버 판정, words는 단어 판정에서 찾은 단어
export type Result = {
  said: string; first: boolean[]; hit: boolean[]; reasons?: string[]; next?: string | null; fallback?: boolean; followed?: boolean;
  verdicts?: Verdict[]; quotes?: (string | null)[]; evidence?: Evidence[][]; words?: (string | null)[];
};

/** 핵심 하나의 판정 이름 */
function status(r: Result, i: number): string {
  if (r.hit[i]) return "짚음";
  return r.verdicts?.[i] === "mentioned" ? "언급만 함" : "빠짐";
}

const lines = (e: Evidence) => e.path + " " + (e.startLine === e.endLine ? e.startLine + "줄" : e.startLine + "~" + e.endLine + "줄");
const basis = { color: "var(--muted)", fontSize: ".84rem", marginTop: ".15rem" } as const;

export function Judged({
  item,
  result,
  say,
  real,
  go,
  showSaid,
}: {
  item: Item;
  result: Result;
  /** 면접관이 이어서 하는 말 */
  say?: string;
  real: boolean;
  go: (path: string[]) => void;
  /** 내 답변을 카드 안에 함께 보여 줄지 (채팅은 말풍선에 이미 있다) */
  showSaid: boolean;
}) {
  const got = result.hit.filter(Boolean).length;
  return (
    <div className="feedback">
      <h3 style={{ fontSize: "1.02rem" }}>
        핵심 {item.points.length}개 중 {got}개를 짚었어요
      </h3>
      {say && <p style={{ color: "var(--muted)", fontSize: ".9rem", marginTop: ".2rem" }}>{say}</p>}
      {result.fallback && <p style={basis}>AI가 시간 안에 답하지 못해 핵심 단어가 있는지로 판정했어요.</p>}
      <ul className="iv-points">
        {item.points.map((p, i) => (
          <li key={p.label} data-hit={result.hit[i]} data-verdict={result.verdicts?.[i]}>
            <b style={{ color: "inherit" }}>
              {result.hit[i] ? "✓ " : "✕ "}
              {status(result, i)}: {p.label}
            </b>
            <p>{p.why}</p>
            {result.reasons?.[i] && <p>{result.reasons[i]}</p>}
            {result.quotes?.[i] && <p>근거가 된 내 답변: “{result.quotes[i]}”</p>}
            {result.evidence?.[i]?.length ? (
              <p>
                코드에서 확인할 곳: {result.evidence[i].map(lines).join(", ")}{" "}
                <button className="link" style={{ padding: 0, fontSize: "inherit" }} onClick={() => go(item.path)}>코드 보기</button>
              </p>
            ) : null}
            {result.words && (
              <p>{result.words[i] ? "답변에 '" + result.words[i] + "'이(가) 있어 짚은 것으로 봤어요." : "이 핵심의 단어가 답변에 없었어요."}</p>
            )}
          </li>
        ))}
      </ul>
      {showSaid && (
        <p style={{ fontSize: ".88rem", lineHeight: 1.6 }}>
          <b>내 답변</b> {result.said || "답하지 않았습니다."}
        </p>
      )}
      <details className="iv-more">
        <summary>납득되는 답변 보기</summary>
        <p>{item.q.strong}</p>
      </details>
      {real && <Thumbs key={"thumbs-" + item.q.id + (result.followed ? "-follow" : "")} target="evaluate" />}
    </div>
  );
}
