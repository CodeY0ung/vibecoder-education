"use client";

import { track } from "@/lib/track";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Point } from "@/lib/mock/interview";
import { matched, pick } from "./levels";
import { canListen, LINGER_MS, nextStep, watchQuiet } from "./voice";
import { api } from "@/lib/api";
import type { EvaluateRequest, EvaluateResponse, InterviewItem, Source } from "@/lib/types";
import { createRecognition, narrate } from "@/lib/speech";
import type { Result } from "./Judged";
import { ModePicker, type Mode } from "./ModePicker";
import { Preparing } from "./Preparing";
import { VideoRoom } from "./VideoRoom";
import { ChatRoom, levelText, type Entry } from "./ChatRoom";
import { Report } from "./Report";
import { CSS } from "./look";
import { useSignedIn } from "./signedIn";
import { keepNote, recordInterview, showNotes, takePractice } from "./notebook";
import { allItems, makePoints, recentAsked, rememberAsked } from "./rubric";
import { newLog, summarize, type CoachLog } from "./coach";

// 면접관 모드는 화상 면접(음성으로 진행)과 채팅 면접 두 가지다. 고른 방식과 자막 설정은 이 브라우저에 기억한다
const MODE_KEY = "vibeon-interview-mode";
const CAPTIONS_KEY = "vibeon-interview-captions";

const WAIT_MS = 15000;
type Phase = "intro" | "setup" | "answer" | "feedback" | "report";

export function Interview({
  active,
  go,
  real,
  sourcesFor,
  store,
  known,
  onToggle,
}: {
  active: boolean;
  go: (path: string[]) => void;
  /** 실제 분석 결과의 면접 항목. 예시 프로젝트면 null */
  real: InterviewItem[] | null;
  /** 판정에 함께 보낼, 그 질문이 있는 기능의 코드 */
  sourcesFor: (path: string[]) => Source[];
  /** 질문과 답변을 보관해도 된다고 사용자가 골랐는지 (선택 동의) */
  store: boolean;
  /** 면접 준비의 "준비됨" 표시. 핵심을 다 짚은 질문은 저절로 켠다 */
  known?: Set<string>;
  onToggle?: (id: string) => void;
}) {
  // [면접 질문] 탭의 질문 전체. 채점 기준이 없는 질문은 시작할 때 만든다
  const items = useMemo(() => allItems(real), [real]);
  // 예시 프로젝트는 서버를 부르지 않아 손님도 쓸 수 있다. 내 프로젝트는 로그인해야 AI 판정을 쓸 수 있다
  const signed = useSignedIn();
  const [phase, setPhase] = useState<Phase>("intro");
  const [count, setCount] = useState(Math.min(3, items.length));
  // 난이도가 섞이게 고르고 쉬운 질문부터 묻는다
  // 오답노트에서 고른 질문만 연습할 때의 질문 id. null이면 전체에서 고른다
  const [only, setOnly] = useState<string[] | null>(null);
  // 면접을 새로 시작할 때마다 바꿔 질문을 다시 고른다
  const [round, setRound] = useState(0);
  const chosen = useMemo(() => {
    if (!only) return pick(items, count, recentAsked());
    const listed = items.filter((x) => only.includes(x.q.id));
    return pick(listed, listed.length);
    // round는 다시 고르라는 신호다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items, count, only, round]);
  // 시작할 때 만든 채점 기준
  const [filled, setFilled] = useState<Record<string, Point[]>>({});
  const [preparing, setPreparing] = useState(false);
  const [prep, setPrep] = useState({ done: 0, total: 0 });
  const run = useRef(0); // 취소하거나 다시 시작하면 늘려서 지난 준비가 면접을 시작하지 않게 한다
  const asked = useMemo(
    () => chosen.map((x) => (x.points.length || !filled[x.q.id] ? x : { ...x, points: filled[x.q.id] })),
    [chosen, filled],
  );
  // 결과 화면에서 오답노트에 담긴 질문
  const [noted, setNoted] = useState<string[]>([]);
  const [index, setIndex] = useState(0);
  const [draft, setDraft] = useState("");
  const [follow, setFollow] = useState<string | null>(null);
  const [results, setResults] = useState<Result[]>([]);
  const [muted, setMuted] = useState(false);
  const [listening, setListening] = useState(false);
  // 화상 면접: 마이크 권한을 받았는지. 채팅 면접: 사용자가 마이크를 켜 두었는지(다음 질문에서도 이어서 듣는다)
  const [micReady, setMicReady] = useState(false);
  const [micOn, setMicOn] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [message, setMessage] = useState("");
  const [replay, setReplay] = useState(0);
  const [judging, setJudging] = useState(false);
  const recognition = useRef<ReturnType<typeof createRecognition>>(null);
  const wanted = useRef(false);
  const hush = useRef<() => void>(() => {});
  // 화상 면접: AI 면접관이 질문을 읽고, 듣고, 판정하고, 다음으로 넘어간다
  const [mode, setMode] = useState<Mode>("chat");
  const [captions, setCaptions] = useState(true);
  const [speaking, setSpeaking] = useState(false);
  const [log, setLog] = useState<Entry[]>([]);
  // 화상 면접에서 브라우저가 잰 목소리·자세 값. 면접을 시작할 때마다 새로
  const coach = useRef<CoachLog>(newLog());
  const [paused, setPaused] = useState(false);
  const [listenable, setListenable] = useState(false);
  const voice = mode === "video";
  const auto = useRef(false);
  auto.current = voice && !paused;
  const quiet = useRef<ReturnType<typeof watchQuiet> | null>(null);
  const linger = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => {
    const can = canListen();
    setListenable(can);
    const saved = localStorage.getItem(MODE_KEY);
    setMode(can && saved !== "chat" ? "video" : "chat");
    setCaptions(localStorage.getItem(CAPTIONS_KEY) !== "off");
  }, []);

  function choose(m: Mode) {
    setMode(m);
    localStorage.setItem(MODE_KEY, m);
  }

  function showCaptions(on: boolean) {
    setCaptions(on);
    localStorage.setItem(CAPTIONS_KEY, on ? "on" : "off");
  }

  // 고른 질문 수가 바뀐 직후에도 화면이 깨지지 않게 범위 안에서 고른다
  const item = asked[Math.min(index, asked.length - 1)];
  const result = results[index];
  const missing = result ? item.points.filter((_, i) => !result.hit[i]) : [];
  // 핵심은 모두 짚었지만 방법 없이 했다고만 말하면 판정 AI가 어떻게 했는지 묻는 꼬리 질문을 준다
  const deeper = !!result && missing.length === 0 && !!result.next && !follow;

  /* 면접관이 말하는 문장 */
  const line =
    phase === "setup"
      ? "면접을 시작하기 전에 마이크와 카메라를 켜 주세요."
      : phase === "answer"
      ? (follow ?? item.q.q)
      : phase === "feedback" && result
        ? sayAfter(missing.map((p) => p.label), !!follow, index + 1 >= count, deeper)
        : "";

  // 채팅 면접은 소리 내어 읽지 않는다
  useEffect(() => {
    if (!active || !line || !voice || phase === "intro" || phase === "report") return;
    setSpeaking(true);
    const cancel = narrate(line, muted, () => {
      setSpeaking(false);
      spoken();
    });
    hush.current = () => {
      cancel();
      setSpeaking(false);
    };
    return () => {
      hush.current();
      clearTimeout(linger.current);
    };
    // spoken은 이 화면의 상태를 그대로 쓰므로 line이 바뀔 때만 다시 건다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, line, muted, replay, voice]);

  /** 면접관이 말을 마쳤을 때. 음성 진행이면 답변을 듣거나 다음으로 넘어간다 */
  function spoken() {
    if (!auto.current) return;
    if (phase === "answer" && !judging) {
      listen(follow ? "" : draft);
    } else if (phase === "feedback" && result) {
      const step = nextStep(missing.length || (deeper ? 1 : 0), !!follow, index + 1 >= count);
      linger.current = setTimeout(() => {
        if (!auto.current) return;
        if (step === "follow") followUp();
        else {
          leave();
          if (step === "next") ask(index + 1);
          else report();
        }
      }, LINGER_MS);
    }
  }

  /** 음성 진행에서 마이크를 켜고, 말이 멈추면 답변을 마친다 */
  function listen(base: string) {
    quiet.current?.cancel();
    let heard = base;
    quiet.current = watchQuiet((spoke) => {
      if (auto.current) submit(spoke ? heard : "");
    });
    startMic(base, (text) => {
      heard = text;
      quiet.current?.heard();
    });
  }

  function pause() {
    setPaused(true);
    quiet.current?.cancel();
    clearTimeout(linger.current);
    stopMic();
    hush.current();
  }

  function resume() {
    setPaused(false);
    auto.current = true;
    setReplay((n) => n + 1); // 지금 문장을 다시 읽고 이어서 진행한다
  }

  useEffect(() => {
    if (!active || phase !== "answer") return;
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [active, phase]);

  function stopMic() {
    quiet.current?.cancel();
    wanted.current = false;
    const r = recognition.current;
    recognition.current = null;
    if (r) {
      r.onresult = () => {};
      r.onend = () => {};
      r.abort();
    }
    setListening(false);
  }

  // 오답노트의 "다시 연습"으로 들어오면 그 질문만 고른 채 시작 화면을 보인다
  useEffect(() => {
    if (!active) return;
    const ids = takePractice();
    if (!ids) return;
    const found = items.filter((x) => ids.includes(x.q.id));
    if (!found.length) return;
    pause();
    setOnly(ids);
    setCount(found.length);
    setIndex(0);
    setResults([]);
    setPhase("intro");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active]);

  useEffect(() => {
    if (!active) stopMic();
    return stopMic;
  }, [active]);

  /* 말이 잠시 끊겨 인식이 끝나도, 사용자가 멈추기 전까지는 이어서 듣는다. */
  function startMic(base: string, onHeard?: (text: string) => void) {
    const r = createRecognition();
    if (!r) {
      setMessage("이 브라우저는 음성 인식을 지원하지 않습니다. Chrome이나 Edge를 쓰거나 글로 답하세요.");
      return;
    }
    hush.current();
    let heard = base;
    r.lang = "ko-KR";
    r.continuous = true;
    r.interimResults = true;
    r.onresult = (e) => {
      const now = Array.from(e.results, (x) => x[0].transcript).join(" ");
      heard = (base + " " + now).trim();
      setDraft(heard);
      onHeard?.(heard);
    };
    r.onerror = (e) => {
      if (e.error === "aborted" || e.error === "no-speech") return;
      wanted.current = false;
      quiet.current?.cancel(); // 듣지 못하는데 조용하다고 "모르겠어요"로 내지 않게
      setMicOn(false);
      setMessage(
        e.error === "not-allowed"
          ? "마이크 권한이 꺼져 있습니다. 주소창에서 허용하거나 글로 답하세요."
          : "음성 인식이 중단됐습니다. 다시 켜거나 글로 답하세요."
      );
    };
    r.onend = () => {
      if (wanted.current) startMic(heard, onHeard);
      else setListening(false);
    };
    recognition.current = r;
    wanted.current = true;
    try {
      r.start();
      setListening(true);
      setMessage("");
    } catch {
      wanted.current = false;
      setListening(false);
      setMessage("마이크를 시작하지 못했습니다. 글로 답하세요.");
    }
  }

  /** 사용 지표: 한 질문을 마칠 때 짚은 핵심 수만 보낸다. 질문과 답변 내용은 보내지 않는다 */
  function leave() {
    if (!real || !result) return;
    track("interview_item", {
      slot: index + 1,
      points: item.points.length,
      hit: result.hit.filter(Boolean).length,
      first: result.first.filter(Boolean).length,
      dontknow: !result.said,
      fallback: !!result.fallback,
      follow: !!result.followed,
    });
  }

  function report() {
    // 사용 지표: 실제 분석 결과로 본 면접의 짚은 핵심 수만 보낸다
    if (real)
      track("interview_done", {
        items: count,
        hit: results.reduce((n, r) => n + r.hit.filter(Boolean).length, 0),
        total: asked.reduce((n, x) => n + x.points.length, 0),
      });
    setNoted(recordInterview(asked, results));
    asked.forEach((x, i) => {
      const r = results[i];
      if (r && r.hit.length && r.hit.every(Boolean) && known && !known.has(x.q.id)) onToggle?.(x.q.id);
    });
    setPhase("report");
  }

  function ask(i: number) {
    stopMic();
    const q = asked[i].q;
    setLog((l) => [...l, { kind: "sys", text: "질문 " + (i + 1) + levelText(q.level) }, { kind: "q", text: q.q, level: q.level, follow: false }]);
    setIndex(i);
    setDraft("");
    setFollow(null);
    setSeconds(0);
    setMessage("");
    setPhase("answer");
  }

  async function begin() {
    if (preparing) return;
    const need = asked.filter((x) => !x.points.length);
    if (need.length) {
      const mine = ++run.current;
      setPrep({ done: 0, total: need.length });
      setPreparing(true);
      const made = await Promise.all(need.map((x) => makePoints(x).then((m) => {
        if (run.current === mine) setPrep((p) => ({ ...p, done: p.done + 1 }));
        return m;
      })));
      // 만든 기준은 취소해도 다음 면접에 쓰도록 남긴다
      setFilled((all) => ({ ...all, ...Object.fromEntries(need.map((x, i) => [x.q.id, made[i].points])) }));
      if (run.current !== mine) return;
      setPreparing(false);
    }
    rememberAsked(asked.map((x) => x.q.id));
    coach.current = newLog();
    setResults([]);
    setLog([]);
    setPaused(false);
    if (voice) {
      // 화상 면접은 질문을 읽기 전에 마이크·카메라를 켜게 안내한다
      setIndex(0);
      setPhase("setup");
      return;
    }
    ask(0);
  }

  /** 화상 면접 시작 안내에서 마이크 권한을 받는다. 스트림은 바로 닫고, 듣기는 질문마다 연다 */
  async function enableMic() {
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      s.getTracks().forEach((t) => t.stop());
      setMicReady(true);
      setPaused(false);
      setMessage("");
    } catch {
      setMessage("마이크를 켜지 못했어요. 주소창에서 마이크를 허용했는지 확인해 주세요.");
    }
  }

  /** 안내를 마치고 첫 질문으로. 마이크 없이 시작하면 자동으로 듣지 않고 글로 답한다 */
  function startFirst() {
    if (phase !== "setup") return;
    if (!micReady) setPaused(true);
    ask(0);
  }

  /** 서버에 뜻으로 판정을 맡긴다. 오류이거나 15초 안에 답이 없으면 null. */
  async function evaluate(said: string): Promise<EvaluateResponse | null> {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), WAIT_MS);
    const body: EvaluateRequest = {
      question: item.q.q,
      points: item.points.map((p) => ({ label: p.label, why: p.why })),
      answer: said.slice(0, 4000),
      sources: sourcesFor(item.path),
      store,
    };
    try {
      const reply = await api<EvaluateResponse>("/api/interview/evaluate", {
        method: "POST",
        body: JSON.stringify(body),
        signal: stop.signal,
      });
      return Array.isArray(reply?.results) && reply.results.length === item.points.length ? reply : null;
    } catch {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function submit(text: string) {
    stopMic();
    const said = [follow ? result?.said : "", text.trim()].filter(Boolean).join(" ");
    setLog((l) => [...l, { kind: "me", text: text.trim() }]);
    setDraft("");
    // 예시 프로젝트와 빈 답변은 서버에 묻지 않고 단어로 판정한다
    let reply: EvaluateResponse | null = null;
    if (real && said) {
      setJudging(true);
      reply = await evaluate(said);
      setJudging(false);
    }
    const words = reply ? undefined : matched(item, said);
    const hit = reply ? reply.results.map((r) => r.hit) : words!.map((w) => w !== null);
    const judged: Result = {
        said,
        hit,
        first: follow ? (result?.first ?? hit) : hit,
        reasons: reply?.results.map((r) => r.reason),
        verdicts: reply?.results.map((r) => r.verdict),
        quotes: reply?.results.map((r) => r.quote),
        evidence: reply?.results.map((r) => r.evidence),
        words,
        next: reply?.followUp,
        fallback: !!real && !!said && !reply,
        followed: !!follow,
      };
    setResults((all) => {
      const next = [...all];
      next[index] = judged;
      return next;
    });
    const lacks = item.points.filter((_, i) => !hit[i]);
    setLog((l) => [...l, { kind: "fb", item, result: judged, say: sayAfter(lacks.map((p) => p.label), !!follow, index + 1 >= count, !lacks.length && !!reply?.followUp && !follow) }]);
    setPhase("feedback");
  }

  function followUp() {
    const q = result?.next || missing[0].follow;
    setLog((l) => [...l, { kind: "q", text: q, follow: true }]);
    setFollow(q);
    setDraft("");
    setSeconds(0);
    setPhase("answer");
  }

  function next() {
    leave();
    if (index + 1 < count) ask(index + 1);
    else report();
  }

  function end() {
    pause();
    setPhase("intro");
  }

  /**
   * 마이크 버튼. 한 번 켜면 면접이 끝날 때까지 다음 질문에서도 이어서 듣고, 끄면 꺼진 채로 둔다.
   * 화상 면접에서 끄면 저절로 진행도 멈춘다.
   */
  function mic() {
    if (voice) {
      if (!paused && micReady) return pause();
      setPaused(false);
      setMicReady(true);
      auto.current = true;
      if (phase === "answer" && !judging) listen(draft);
      return;
    }
    if (micOn) {
      setMicOn(false);
      stopMic();
    } else {
      setMicOn(true);
      setMessage("");
      if (phase === "answer" && !judging) startMic(draft);
    }
  }

  // 채팅 면접: 마이크를 켜 두었으면 새 질문·꼬리 질문에서 다시 듣는다
  useEffect(() => {
    if (!active || voice || !micOn || phase !== "answer" || judging || listening) return;
    startMic(draft);
    // 질문이 바뀔 때만 다시 건다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, voice, micOn, phase, index, follow]);

  function again() {
    stopMic();
    quiet.current?.cancel();
    hush.current();
    // 꺼 둔 마이크는 다시 듣기로 켜지지 않는다
    auto.current = voice && !paused;
    setReplay((n) => n + 1);
  }

  const counts = [...new Set([Math.min(3, items.length), Math.min(6, items.length)])];
  function everything() {
    setIndex(0);
    setResults([]);
    setOnly(null);
    setCount(Math.min(3, items.length));
    setRound((n) => n + 1);
  }
  function keep(i: number, on: boolean) {
    keepNote(asked[i], results[i], on);
    const id = asked[i].q.id;
    setNoted((ids) => (on ? [...ids.filter((x) => x !== id), id] : ids.filter((x) => x !== id)));
  }
  let body: React.ReactNode;
  if (phase === "intro" && preparing)
    body = <Preparing done={prep.done} total={prep.total} picked={asked.length} cancel={() => { run.current += 1; setPreparing(false); }} />;
  else if (phase === "intro")
    body = <ModePicker mode={mode} setMode={choose} counts={counts} count={count} setCount={setCount} listenable={listenable} real={!!real} locked={!!real && signed === false} begin={begin} preparing={preparing}
      only={only ? asked.length : 0} everything={everything} />;
  else if (phase === "report")
    body = (
      <Report asked={asked} results={results} go={go} again={() => { everything(); setPhase("intro"); }}
        noted={noted} keep={keep} notes={showNotes} coaching={summarize(coach.current)} />
    );
  else {
    const room = {
      active, phase, index, count, item, follow, line, seconds, speaking, listening, judging, paused, draft, setDraft, message, result,
      missing: missing.length, deeper, real: !!real, go, muted, setMuted,
      micOn: voice ? !paused && micReady : micOn, micReady, enableMic, startFirst,
      onMic: mic, onReplay: again, submit, followUp, next, end, isLast: index + 1 >= count,
      sample: real ? null : (text: string) => { if (voice) pause(); else { setMicOn(false); stopMic(); } setDraft(text); },
    };
    body = voice ? <VideoRoom {...room} captions={captions} setCaptions={showCaptions} coach={coach.current} /> : <ChatRoom {...room} log={log} listenable={listenable} />;
  }

  return (
    <article className="interview" style={{ maxWidth: "none", padding: 0, display: "block" }}>
      <style>{CSS}</style>
      {body}
    </article>
  );
}

/** 판정 뒤 면접관이 하는 말 */
function sayAfter(missing: string[], followed: boolean, last: boolean, deeper = false): string {
  if (missing.length === 0) return deeper ? "좋습니다. 핵심은 짚으셨어요. 어떻게 했는지 조금 더 듣고 싶어요." : "좋습니다. 핵심을 모두 짚었어요.";
  // 꼬리 질문까지 답했으면 더 묻지 않고 넘어간다
  if (followed) return "핵심 " + missing.length + "가지가 아직 빠졌습니다. " + (last ? "면접을 마칠게요." : "다음 질문으로 넘어갈게요.");
  return "핵심 " + missing.length + "가지가 빠졌습니다. " + missing[0] + " 부분을 더 듣고 싶어요.";
}
