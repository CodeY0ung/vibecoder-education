"use client";
// 채팅 면접 모드: 질문은 왼쪽, 내 답은 오른쪽 말풍선. 판정과 꼬리 질문도 대화로 쌓인다. 윤성혜 담당
import { useEffect, useRef } from "react";
import type { Item } from "@/lib/mock/interview";
import { Judged, type Result } from "./Judged";
import { Icon, Wave } from "./look";
import { LEVEL_NAMES } from "./levels";
import type { RoomProps } from "./VideoRoom";

/** 대화에 쌓이는 한 줄 */
export type Entry =
  | { kind: "sys"; text: string }
  | { kind: "q"; text: string; level?: 1 | 2 | 3; follow: boolean }
  | { kind: "me"; text: string }
  | { kind: "fb"; item: Item; result: Result; say: string };

const clock = (s: number) => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");

function Avatar({ on = false }: { on?: boolean }) {
  return (
    <span className="iv-ava" aria-hidden="true">
      <Wave on={on} bars={5} />
    </span>
  );
}

export function ChatRoom(p: RoomProps & { log: Entry[]; listenable: boolean }) {
  const feed = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);
  const asking = p.phase === "answer";

  useEffect(() => {
    const f = feed.current;
    if (f) f.scrollTo({ top: f.scrollHeight, behavior: "smooth" });
  }, [p.log.length, p.judging]);

  // 질문이 오면 바로 쓸 수 있게 입력칸에 커서를 둔다
  useEffect(() => {
    if (p.active && asking) box.current?.focus();
  }, [p.active, asking, p.log.length]);

  return (
    <div className="iv-chat iv-light">
      <div className="iv-head">
        <Avatar on={p.judging} />
        <div>
          <b>AI 면접관</b>
          <small>채팅 면접 · 질문 {p.index + 1} / {p.count}</small>
        </div>
        <span className="iv-prog" aria-hidden="true" style={{ marginLeft: ".6rem" }}>
          {Array.from({ length: p.count }, (_, i) => <i key={i} data-on={i <= p.index} />)}
        </span>
        <span style={{ flex: 1 }} />
        {asking && <span style={{ fontSize: ".85rem", color: "var(--muted)", fontVariantNumeric: "tabular-nums" }}>{clock(p.seconds)}</span>}
        <button className="iv-btn" onClick={p.end}>그만두기</button>
      </div>

      <div className="iv-feed" ref={feed} aria-live="polite">
        {p.log.map((e, i) =>
          e.kind === "sys" ? (
            <span key={i} className="iv-sys">{e.text}</span>
          ) : e.kind === "q" ? (
            <div key={i} className="iv-m">
              <Avatar />
              <div className="iv-b">
                {e.follow ? <span className="iv-level">꼬리 질문</span> : null}
                {e.text}
              </div>
            </div>
          ) : e.kind === "me" ? (
            <div key={i} className="iv-m" data-me="true">
              <div className="iv-b">{e.text || "모르겠어요."}</div>
            </div>
          ) : (
            <div key={i} className="iv-m" style={{ maxWidth: "none" }}>
              <Avatar />
              <div className="iv-fb">
                <Judged item={e.item} result={e.result} say={e.say} real={p.real} go={p.go} showSaid={false} />
              </div>
            </div>
          )
        )}
        {p.judging && (
          <div className="iv-m">
            <Avatar on />
            <div className="iv-b" aria-label="면접관이 답변을 읽는 중">
              <span className="iv-typing"><i /><i /><i /></span>
            </div>
          </div>
        )}
      </div>

      <section className="iv-in reply">
        {asking && p.sample && (
          <div className="iv-samples">
            <span>시연용 예시 답변 넣기</span>
            <button onClick={() => p.sample!(p.item.q.weak)}>아쉬운 답변</button>
            <button onClick={() => p.sample!(p.item.q.strong)}>좋은 답변</button>
            <span style={{ flex: 1 }} />
            <span>Enter 보내기 · Shift+Enter 줄바꿈</span>
          </div>
        )}
        {p.listenable && !p.micOn && asking && p.index === 0 && !p.follow && (
          <p className="iv-mic-hint" role="status">마이크를 켜 주세요. 켜 두면 다음 질문에서도 계속 들어요. 글로 답해도 돼요.</p>
        )}
        {p.message && <p role="status" style={{ color: "var(--bad)", fontSize: ".85rem" }}>{p.message}</p>}
        <div className="iv-box">
          <textarea
            ref={box}
            aria-label="내 답변"
            rows={2}
            value={p.draft}
            disabled={!asking || p.judging}
            readOnly={p.listening}
            onChange={(e) => p.setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                if (p.draft.trim() && !p.judging) p.submit(p.draft);
              }
            }}
            placeholder={asking ? "답을 적어 주세요" : "위의 피드백을 보고 다음으로 넘어가세요"}
          />
          {asking ? (
            <>
              {p.listenable && (
                <button className="iv-icon" aria-pressed={p.micOn} aria-label={p.micOn ? "마이크 끄기" : "말로 답하기"} title={p.micOn ? "마이크 켜짐: 다음 질문에서도 계속 들어요. 누르면 꺼요" : "마이크를 켜면 말로 답할 수 있어요"} disabled={p.judging} onClick={p.onMic}>
                  <Icon name="mic" />
                </button>
              )}
              <button className="iv-btn" disabled={p.judging} onClick={() => p.submit("")}>모르겠어요</button>
              <button className="iv-btn" data-kind="send" disabled={!p.draft.trim() || p.judging} onClick={() => p.submit(p.draft)}>
                보내기 <Icon name="send" size={15} />
              </button>
            </>
          ) : (
            <>
              {(p.missing > 0 || p.deeper) && !p.follow && (
                <button className="iv-btn" data-kind="go" onClick={p.followUp}>꼬리 질문에 답하기</button>
              )}
              <button className="iv-btn" data-kind={(p.missing > 0 || p.deeper) && !p.follow ? undefined : "send"} onClick={p.next}>
                {p.isLast ? "결과 보기" : "다음 질문"}
              </button>
            </>
          )}
        </div>
      </section>
    </div>
  );
}

export const levelText = (level?: 1 | 2 | 3) => (level ? " · " + LEVEL_NAMES[level] : "");
