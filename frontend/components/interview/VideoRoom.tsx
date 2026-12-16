"use client";
// 화상 면접 모드: 내 화면을 크게, AI 면접관은 오른쪽 위 작은 창(음성 파형). 윤성혜 담당
// 카메라 영상은 이 화면에서만 보여 주고 저장하거나 보내지 않는다.
import { useEffect, useRef, useState } from "react";
import type { Item } from "@/lib/mock/interview";
import { Judged, type Result } from "./Judged";
import { Icon, Wave } from "./look";
import { LEVEL_NAMES } from "./levels";
import { QUIET_MS } from "./voice";
import { LOUD, RATE, useCoach, type CoachLog } from "./coach";

const clock = (s: number) => Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");

export type RoomProps = {
  active: boolean;
  phase: "setup" | "answer" | "feedback";
  /** 사용자가 마이크를 켜 두었는지(질문이 바뀌어도 유지) */
  micOn: boolean;
  /** 화상 면접 시작 안내: 마이크 권한을 받았는지 */
  micReady: boolean;
  enableMic: () => void;
  startFirst: () => void;
  index: number;
  count: number;
  item: Item;
  follow: string | null;
  /** 면접관이 지금 하는 말 */
  line: string;
  seconds: number;
  speaking: boolean;
  listening: boolean;
  judging: boolean;
  paused: boolean;
  draft: string;
  setDraft: (s: string) => void;
  message: string;
  result: Result | undefined;
  missing: number;
  /** 핵심은 모두 짚었지만 방법 없이 했다고만 말해 꼬리 질문이 있음 */
  deeper: boolean;
  real: boolean;
  go: (path: string[]) => void;
  muted: boolean;
  setMuted: (m: boolean) => void;
  /** 마이크 버튼: 듣는 중이면 멈추고, 아니면 듣기 시작 */
  onMic: () => void;
  onReplay: () => void;
  submit: (text: string) => void;
  followUp: () => void;
  next: () => void;
  end: () => void;
  isLast: boolean;
  /** 시연용 예시 답변 넣기 (예시 프로젝트만) */
  sample: ((text: string) => void) | null;
};

/** 막대에서 알맞은 범위(초록)와 지금 값(흰 눈금). 값은 0~1 */
function Meter({ name, value, from, to }: { name: string; value: number | null; from: number; to: number }) {
  return (
    <div className="iv-gauge">
      <span>{name}</span>
      <div>
        <i style={{ left: `${from * 100}%`, width: `${(to - from) * 100}%` }} />
        {value !== null && <b style={{ left: `${Math.max(0, Math.min(1, value)) * 100}%` }} />}
      </div>
    </div>
  );
}

const ago = (at: number, now: number) => (now - at < 3000 ? "방금" : Math.round((now - at) / 1000) + "초 전");

export function VideoRoom(p: RoomProps & { captions: boolean; setCaptions: (on: boolean) => void; coach: CoachLog }) {
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const [camera, setCamera] = useState(false);
  const [camError, setCamError] = useState("");

  function stopCamera() {
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    setCamera(false);
  }

  async function toggleCamera() {
    if (camera) return stopCamera();
    setCamError("");
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      stream.current = s;
      setCamera(true);
    } catch {
      setCamError("카메라를 켜지 못했어요. 주소창에서 카메라를 허용했는지 확인해 주세요.");
    }
  }

  useEffect(() => {
    if (camera && video.current && stream.current) video.current.srcObject = stream.current;
  }, [camera]);

  // 면접관 모드를 떠나거나 화면이 사라지면 카메라를 끈다
  useEffect(() => {
    if (!p.active) stopCamera();
  }, [p.active]);
  useEffect(() => stopCamera, []);

  // 시작 안내에서 마이크와 카메라를 모두 켜면 바로 첫 질문으로 간다
  useEffect(() => {
    if (p.phase !== "setup" || !p.micReady || !camera) return;
    const t = setTimeout(p.startFirst, 800);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [p.phase, p.micReady, camera]);

  const live = useCoach({ active: p.active, listening: p.listening, draft: p.draft, index: p.index, log: p.coach, video, camera });
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, []);
  // 막대: 말 빠르기는 분당 0~500음절, 크기는 0~0.4, 화면 위치는 가운데(0.5)에서 벗어난 정도
  const RATE_MAX = 600;
  const asking = p.phase === "answer";
  const state = p.judging
    ? { text: "답변을 확인하는 중", hint: "15초 안에 끝나요" }
    : p.speaking
      ? null
      : p.listening
        ? { text: "듣는 중", hint: QUIET_MS / 1000 + "초 조용하면 답변 마침" }
        : p.paused && asking
          ? { text: "멈춤", hint: "마이크를 누르면 이어서 들어요" }
          : null;

  return (
    <div className="iv-video">
      <div className="iv-top">
        <span><span className="iv-dot" /><b>화상 면접</b></span>
        <span>질문 {p.index + 1} / {p.count}</span>
        <span className="iv-prog" aria-hidden="true">
          {Array.from({ length: p.count }, (_, i) => <i key={i} data-on={i <= p.index} />)}
        </span>
        {p.follow && asking && <span style={{ color: "var(--mark)", fontWeight: 700 }}>꼬리 질문</span>}
        <span style={{ flex: 1 }} />
        {asking && <span>{clock(p.seconds)}</span>}
        {p.item.q.level && <span className="iv-level">{LEVEL_NAMES[p.item.q.level]}</span>}
      </div>

      <div className="iv-stage">
        {camera ? (
          <video ref={video} autoPlay muted playsInline aria-label="내 카메라" />
        ) : (
          <div className="iv-ghost">
            <svg width="40%" height="70%" viewBox="0 0 100 80" preserveAspectRatio="xMidYMax meet" aria-hidden="true" style={{ position: "absolute", bottom: 0 }}>
              <circle cx="50" cy="32" r="15" fill="#4f4f5a" />
              <path d="M18 82c0-20 14-31 32-31s32 11 32 31z" fill="#4f4f5a" />
            </svg>
            <span style={{ position: "relative", marginBottom: "35%" }}>{camError || "카메라를 켜면 내 모습이 보여요"}</span>
          </div>
        )}
        {camera && <span className="iv-guide" aria-hidden="true" />}
        <span className="iv-tag" style={{ left: "1rem", bottom: "1rem" }}>나</span>
        {state && (
          <span className="iv-state" role="status">
            {state.text}
            {p.listening && <Wave on className="iv-wave-sm" bars={6} />}
            {state.hint && <small>{state.hint}</small>}
          </span>
        )}

        <div className="iv-pip" data-on={p.speaking}>
          <Wave on={p.speaking} />
          {p.speaking && <span className="iv-say">말하는 중</span>}
          <span className="iv-tag">AI 면접관</span>
        </div>

        {asking && <aside className="iv-coach" aria-label="실시간 코칭">
          <div className="iv-coach-head"><b>실시간 코칭</b><small>참고용</small></div>
          <Meter name="말 빠르기" value={live.rate === null ? null : live.rate / RATE_MAX} from={RATE.slow / RATE_MAX} to={RATE.fast / RATE_MAX} />
          <Meter name="목소리 크기" value={live.loud === null ? null : live.loud / 0.4} from={LOUD.quiet / 0.4} to={LOUD.loud / 0.4} />
          <Meter name="화면 위치" value={live.place === null ? null : 0.5 + live.place / 2} from={0.4} to={0.6} />
          {live.hints.length > 0 ? (
            <ul>
              {live.hints.map((h) => (
                <li key={h.id} data-level={h.level}>
                  {h.text}
                  <small>{h.detail} · {ago(h.at, now)}</small>
                </li>
              ))}
            </ul>
          ) : (
            <p>
              {live.pose === "loading" ? "자세 분석을 준비하는 중이에요…"
                : live.pose === "failed" ? "자세 분석을 불러오지 못했어요. 목소리만 봐요."
                : camera ? "말하기 시작하면 목소리와 자세를 봐요."
                : "마이크로 말하면 목소리를, 카메라를 켜면 자세도 봐요."}
            </p>
          )}
        </aside>}

        {p.phase === "setup" && (
          <div className="iv-setup" role="dialog" aria-label="시작 안내">
            <h2>면접을 시작하기 전에 켜 주세요</h2>
            <p>켜 두면 면접이 끝날 때까지 다음 질문에서도 계속 켜져 있어요.</p>
            <div className="iv-setup-row" data-on={p.micReady}>
              <div><b>마이크를 켜 주세요</b><small>말로 답하고, 말 빠르기와 목소리를 재요. 켠 뒤 1초쯤 조용히 있다가 답하세요.</small></div>
              {p.micReady ? <span className="iv-setup-ok">켜짐</span> : <button className="iv-btn" data-kind="go" onClick={p.enableMic}><Icon name="mic" size={16} /> 마이크 켜기</button>}
            </div>
            <div className="iv-setup-row" data-on={camera}>
              <div><b>카메라를 켜 주세요</b><small>자세와 시선을 봐요. 영상은 저장하지 않아요.</small></div>
              {camera ? <span className="iv-setup-ok">켜짐</span> : <button className="iv-btn" data-kind="go" onClick={toggleCamera}><Icon name="camera" size={16} /> 카메라 켜기</button>}
            </div>
            {camError && <p className="iv-setup-err">{camError}</p>}
            {p.message && <p className="iv-setup-err">{p.message}</p>}
            <div className="iv-setup-foot">
              <small>{p.micReady && camera ? "곧 첫 질문으로 넘어가요" : "켜지 않고 하려면 바로 시작해도 돼요(글로 답하기, 카메라 없이)"}</small>
              <button className="iv-btn" style={{ background: "#fff", color: "#111", fontWeight: 700 }} onClick={p.startFirst}>첫 질문 듣기</button>
            </div>
          </div>
        )}

        {p.phase === "feedback" && p.result && (
          <div className="iv-judge">
            <Judged item={p.item} result={p.result} real={p.real} go={p.go} showSaid />
          </div>
        )}

        {p.captions && p.line && (
          <div className="iv-cap" aria-live="polite" style={p.phase === "feedback" ? { width: "min(50%, 40rem)", left: "1rem", transform: "none" } : undefined}>
            <small>자막</small>
            {p.line}
          </div>
        )}
        {!p.captions && <span aria-live="polite" style={{ position: "absolute", width: 1, height: 1, overflow: "hidden", clip: "rect(0 0 0 0)" }}>{p.line}</span>}
      </div>

      {asking && (
        <section className="reply" style={{ gap: ".5rem" }}>
          <div className="iv-mine">
            <b>내 답변</b>
            <textarea
              aria-label="내 답변"
              rows={1}
              value={p.draft}
              readOnly={p.listening || p.judging}
              onChange={(e) => p.setDraft(e.target.value)}
              placeholder="말한 내용이 여기에 적혀요. 직접 써도 돼요."
            />
          </div>
          {p.sample && (
            <div className="iv-samples">
              <span>시연용 예시 답변 넣기</span>
              <button onClick={() => p.sample!(p.item.q.weak)}>아쉬운 답변</button>
              <button onClick={() => p.sample!(p.item.q.strong)}>좋은 답변</button>
            </div>
          )}
        </section>
      )}
      {p.message && <p className="iv-note" role="status">{p.message}</p>}

      <div className="iv-bar">
        <button className="iv-ib" aria-pressed={p.micOn} disabled={p.judging || p.phase === "setup"} onClick={p.onMic}
          title={p.micOn ? "켜짐: 다음 질문에서도 계속 들어요. 누르면 꺼요" : "꺼짐: 누르면 켜요"}>
          <div><Icon name="mic" /></div>
          <span>{p.micOn ? "마이크 켜짐" : "마이크 꺼짐"}</span>
        </button>
        <button className="iv-ib" aria-pressed={camera} onClick={toggleCamera}>
          <div><Icon name="camera" /></div>
          <span>카메라</span>
        </button>
        <button className="iv-ib" aria-pressed={p.captions} onClick={() => p.setCaptions(!p.captions)}>
          <div><Icon name="captions" /></div>
          <span>자막</span>
        </button>
        <button className="iv-ib" disabled={p.judging} onClick={p.onReplay}>
          <div><Icon name="replay" /></div>
          <span>다시 듣기</span>
        </button>
        <button className="iv-ib" aria-pressed={!p.muted} onClick={() => p.setMuted(!p.muted)}>
          <div><Icon name={p.muted ? "muted" : "sound"} /></div>
          <span>{p.muted ? "소리 꺼짐" : "소리"}</span>
        </button>
        <span className="iv-sep" />
        {p.phase === "setup" ? null : asking ? (
          <>
            <button className="iv-pb" data-kind="go" disabled={!p.draft.trim() || p.judging} onClick={() => p.submit(p.draft)}>
              {p.judging ? "확인하는 중" : "답변 마치기"}
            </button>
            <button className="iv-pb" disabled={p.judging} onClick={() => p.submit("")}>모르겠어요</button>
          </>
        ) : (
          <>
            {(p.missing > 0 || p.deeper) && !p.follow && (
              <button className="iv-pb" data-kind="go" onClick={p.followUp}>꼬리 질문에 답하기</button>
            )}
            <button className="iv-pb" data-kind={(p.missing > 0 || p.deeper) && !p.follow ? undefined : "go"} onClick={p.next}>
              {p.isLast ? "결과 보기" : "다음 질문"}
            </button>
          </>
        )}
        <button className="iv-pb" data-kind="end" onClick={p.end}>끝내기</button>
      </div>
    </div>
  );
}
