"use client";

import { useEffect, useRef, useState } from "react";
import { findAnswer, suggestions, type Answer, type Context, type Step } from "@/lib/mock/answers";
import { createRecognition, narrate } from "@/lib/speech";
import { VisualView } from "./Visual";

export function Assistant({
  open,
  setOpen,
  context,
  onStep,
}: {
  open: boolean;
  setOpen: (v: boolean) => void;
  context: Context;
  onStep: (s: Step | null) => void;
}) {
  const [text, setText] = useState("");
  const [asked, setAsked] = useState("");
  const [answer, setAnswer] = useState<Answer | null>(null);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [finished, setFinished] = useState(false);
  const [muted, setMuted] = useState(false);
  const [listening, setListening] = useState(false);
  const [message, setMessage] = useState("");
  const recognition = useRef<ReturnType<typeof createRecognition>>(null);
  /** 설명이 직접 연 주소. 이와 다른 곳으로 가면 사용자가 움직인 것이다. */
  const expected = useRef("");
  const step = answer?.steps[index] ?? null;

  useEffect(() => {
    onStep(open ? step : null);
    if (!open || !step) return;
    expected.current = "#/map" + (step.path.length ? "/" + step.path.join("/") : "");
    if (window.location.hash !== expected.current) window.location.hash = expected.current;
  }, [open, step, onStep]);

  useEffect(() => {
    if (!open || !playing || !answer || !step) return;
    return narrate(step.say, muted, () => {
      if (index < answer.steps.length - 1) setIndex(index + 1);
      else {
        setPlaying(false);
        setFinished(true);
      }
    });
  }, [open, playing, answer, step, index, muted]);

  useEffect(() => {
    const moved = () => {
      if (expected.current && window.location.hash !== expected.current) setPlaying(false);
    };
    window.addEventListener("hashchange", moved);
    return () => {
      window.removeEventListener("hashchange", moved);
      recognition.current?.abort();
      onStep(null);
    };
  }, [onStep]);

  function ask(question: string) {
    const q = question.trim();
    if (!q) return;
    const found = findAnswer(q, context);
    setAsked(q);
    setText("");
    setAnswer(found && { ...found, steps: found.steps.map((s) => ({ ...s, lines: s.lines && [s.lines[0], s.lines[1]] })) });
    setIndex(0);
    setFinished(false);
    setPlaying(!!found);
    setMessage(found ? "" : "시연판은 준비된 질문에만 답합니다. 아래 예시 중에서 골라 보세요.");
  }

  // 음성 인식 콜백은 늦게 불리므로 항상 최신 화면 맥락을 쓰게 한다.
  const latestAsk = useRef(ask);
  latestAsk.current = ask;

  function listen() {
    if (listening) {
      recognition.current?.abort();
      return;
    }
    const r = createRecognition();
    if (!r) {
      setMessage("이 브라우저는 음성 인식을 지원하지 않습니다. Chrome이나 Edge를 쓰거나 글로 입력하세요.");
      return;
    }
    setPlaying(false);
    setMessage("");
    r.lang = "ko-KR";
    r.interimResults = true;
    r.onresult = (e) => {
      const said = Array.from(e.results, (x) => x[0].transcript).join("");
      setText(said);
      if (e.results[e.results.length - 1].isFinal) latestAsk.current(said);
    };
    r.onerror = (e) => {
      if (e.error === "aborted") return;
      setMessage(
        e.error === "not-allowed"
          ? "마이크 권한이 꺼져 있습니다. 주소창에서 허용하거나 글로 입력하세요."
          : "음성을 알아듣지 못했습니다. 다시 말하거나 글로 입력하세요."
      );
    };
    r.onend = () => setListening(false);
    recognition.current = r;
    try {
      r.start();
      setListening(true);
    } catch {
      setMessage("마이크를 시작하지 못했습니다. 글로 입력하세요.");
    }
  }

  function jump(i: number) {
    setIndex(i);
    setFinished(false);
  }

  function close() {
    recognition.current?.abort();
    setPlaying(false);
    setOpen(false);
  }

  if (!open)
    return (
      <button className="ask-open" onClick={() => setOpen(true)}>
        말로 물어보기
      </button>
    );

  return (
    <aside className="assistant" aria-label="질문 도우미">
      <div className="a-head">
        <h2>말로 물어보기</h2>
        <button aria-pressed={muted} onClick={() => setMuted(!muted)}>
          {muted ? "소리 켜기" : "소리 끄기"}
        </button>
        <button onClick={close}>닫기</button>
      </div>

      <div className="a-body">
        {asked && <p className="asked">{asked}</p>}
        {message && <p className="a-message" role="status">{message}</p>}

        {answer && step && (
          <>
            <h3>{answer.title}</h3>
            {step.visual && <VisualView v={step.visual} />}
            <p className="say" aria-live={muted ? "polite" : "off"}>{step.say}</p>
            <div className="controls">
              <button disabled={index === 0} onClick={() => jump(index - 1)}>이전</button>
              <button
                className="play"
                onClick={() => {
                  if (finished) jump(0);
                  // 다른 화면으로 옮겨 갔다면 설명하던 곳으로 되돌아간다.
                  else if (!playing) window.location.hash = expected.current;
                  setPlaying(!playing);
                }}
              >
                {playing ? "멈춤" : finished ? "다시 듣기" : "이어 듣기"}
              </button>
              <button disabled={index === answer.steps.length - 1} onClick={() => jump(index + 1)}>다음</button>
              <span>
                {index + 1} / {answer.steps.length}
              </span>
            </div>
            {finished && answer.yourTurn && (
              <div className="your-turn">
                <b>이번엔 직접 설명해 보세요</b>
                <p>{answer.yourTurn}</p>
              </div>
            )}
          </>
        )}

        <ul className="chips">
          {suggestions(context).map((s) => (
            <li key={s}>
              <button onClick={() => ask(s)}>{s}</button>
            </li>
          ))}
        </ul>
      </div>

      <form
        className="a-input"
        onSubmit={(e) => {
          e.preventDefault();
          ask(text);
        }}
      >
        <button type="button" className="mic" data-on={listening} onClick={listen}>
          {listening ? "듣는 중, 누르면 취소" : "마이크 켜고 질문하기"}
        </button>
        <div className="row">
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="글로 물어봐도 됩니다" aria-label="질문 입력" />
          <button type="submit" className="primary">묻기</button>
        </div>
        <small>시연판은 준비된 답변만 보여줍니다. 음성 인식은 브라우저 제공사의 서버를 거칠 수 있습니다.</small>
      </form>
    </aside>
  );
}
