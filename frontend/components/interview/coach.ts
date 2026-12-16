// 화상 면접 코칭: 목소리(말 빠르기·크기·억양·긴 멈춤)와 자세(얼굴 위치·기울기·정면). 윤성혜 담당
// 소리와 영상은 이 브라우저 안에서만 분석하고, 저장하거나 서버로 보내지 않는다. 값은 참고용이다.
import { useEffect, useRef, useState } from "react";

// 자세 분석 모델. 처음 켤 때 한 번 받아 온다
const WASM_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.4.0/wasm";
const FACE_MODEL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";

const TICK_MS = 100;
const POSE_MS = 250;
const SPEAKING_RMS = 0.012; // 이보다 크면 말하는 중으로 본다(가장 낮은 값)
const QUIET_TICKS = 5; // 듣기 시작 후 이만큼(0.5초) 방 소음을 재서 말하는 중의 기준을 올린다
const HINT_AFTER_MS = 10000; // 이만큼 말한 뒤부터 빠르기 안내를 띄운다
const LONG_PAUSE_MS = 2000; // 말하다가 이만큼 멈추면 긴 멈춤 (3초면 답변이 끝난다)
const HINT_GAP_MS = 8000; // 같은 안내를 다시 띄우기까지

/**
 * 기준. AI Hub 채용면접 ICT 답변 음성 700개를 같은 방식으로 잰 분포(12-16, 맥 안에서만 잼):
 * 분당 음절 하위 10% 309, 중간 407, 상위 10% 469 → 가장 느린·빠른 10%에게만 안내한다.
 * 그 글에는 '어', '음'도 적혀 있지만 브라우저 음성 인식은 추임새와 영어 낱말을 줄여 적어 5~10% 낮게 나온다.
 * 그래서 '느려요'는 하위 10%(309)보다 낮은 280으로 둔다.
 */
export const RATE = { slow: 280, fast: 470 };
export const LOUD = { quiet: 0.03, loud: 0.3 };
// 음높이 표준편차가 이보다 작으면 단조롭다. 실제 답변은 하위 10% 3.5반음, 중간 4.6반음.
// 브라우저 마이크는 잡음으로 값이 흔들리기 쉬워 3.5보다 낮게 잡았다
export const FLAT_SEMITONES = 2.5;

export type Level = "good" | "warn" | "bad";
export type Hint = { id: number; kind: string; text: string; detail: string; level: Level; at: number };

/** 질문 하나에서 잰 값 */
export type Sample = {
  index: number;
  chars: number; // 말한 글자 수(공백 제외)
  speakingMs: number;
  rmsSum: number;
  rmsCount: number;
  pitches: number[]; // 반음 단위
  pauses: number; // 긴 멈춤 수
  frames: number; // 자세를 잰 횟수
  front: number; // 정면·가운데에 있던 횟수
  away: number; // 얼굴이 안 보이거나 옆을 본 횟수
  offCenter: number;
  tilted: number;
};

export type CoachLog = { samples: Sample[]; usedCamera: boolean; usedMic: boolean };
export const newLog = (): CoachLog => ({ samples: [], usedCamera: false, usedMic: false });

const blank = (index: number): Sample => ({
  index, chars: 0, speakingMs: 0, rmsSum: 0, rmsCount: 0, pitches: [], pauses: 0, frames: 0, front: 0, away: 0, offCenter: 0, tilted: 0,
});

function sampleOf(log: CoachLog, index: number): Sample {
  let s = log.samples.find((x) => x.index === index);
  if (!s) log.samples.push((s = blank(index)));
  return s;
}

const letters = (text: string) => text.replace(/\s/g, "").length;

/** 자기상관으로 찾은 기본 음높이(Hz). 목소리가 아니면 null */
function pitchOf(buf: Float32Array, rate: number): number | null {
  const min = Math.floor(rate / 400);
  const max = Math.floor(rate / 70);
  let best = 0;
  let lag = -1;
  for (let l = min; l <= max; l++) {
    let sum = 0;
    for (let i = 0; i + l < buf.length; i++) sum += buf[i] * buf[i + l];
    if (sum > best) {
      best = sum;
      lag = l;
    }
  }
  let energy = 0;
  for (const v of buf) energy += v * v;
  return lag > 0 && best / energy > 0.4 ? rate / lag : null;
}

const spread = (xs: number[]) => {
  if (xs.length < 5) return null;
  const mean = xs.reduce((a, b) => a + b, 0) / xs.length;
  return Math.sqrt(xs.reduce((a, b) => a + (b - mean) ** 2, 0) / xs.length);
};

/** 분당 음절 수. 말한 시간이 너무 짧으면 null */
export const rateOf = (s: { chars: number; speakingMs: number }) => (s.speakingMs > 3000 ? Math.round((s.chars / s.speakingMs) * 60000) : null);
export const loudOf = (s: Sample) => (s.rmsCount ? s.rmsSum / s.rmsCount : null);
export const pitchSpread = (s: Sample) => spread(s.pitches);

type Live = { rate: number | null; loud: number | null; place: number | null; hints: Hint[]; pose: "off" | "loading" | "on" | "failed" };

/**
 * 화상 면접 화면의 코칭. listening일 때 소리를, camera가 켜져 있으면 영상을 잰다.
 * 잰 값은 log에 질문마다 쌓아 결과 화면이 쓴다.
 */
export function useCoach({
  active, listening, draft, index, log, video, camera,
}: {
  active: boolean; listening: boolean; draft: string; index: number; log: CoachLog;
  video: React.RefObject<HTMLVideoElement | null>; camera: boolean;
}): Live {
  const [live, setLive] = useState<Live>({ rate: null, loud: null, place: null, hints: [], pose: "off" });
  const last = useRef<Record<string, number>>({});
  const nextId = useRef(1);
  const text = useRef(draft);
  text.current = draft;
  const indexRef = useRef(index);
  indexRef.current = index;

  function hint(kind: string, textOf: string, detail: string, level: Level) {
    const now = Date.now();
    if (now - (last.current[kind] ?? 0) < HINT_GAP_MS) return;
    last.current[kind] = now;
    setLive((l) => ({ ...l, hints: [{ id: nextId.current++, kind, text: textOf, detail, level, at: now }, ...l.hints].slice(0, 4) }));
  }

  // 목소리: 마이크를 듣는 동안만 잰다
  useEffect(() => {
    if (!active || !listening) return;
    let stop = false;
    let stream: MediaStream | null = null;
    let ctx: AudioContext | null = null;
    let timer: ReturnType<typeof setInterval> | undefined;
    const sample = sampleOf(log, index);
    const base = letters(text.current);
    const counted = sample.chars;
    let quietSince = 0;
    let spoke = false;
    let paused = false;
    // 인식 글자는 말보다 1~2초 늦게 들어온다. 글자가 늘 때까지 말한 시간을 모아 두었다가 그때 더한다
    let pending = 0;
    let seen = sample.chars;
    const room: number[] = [];
    let floor = SPEAKING_RMS;
    navigator.mediaDevices?.getUserMedia({ audio: true, video: false }).then((s) => {
      if (stop) return s.getTracks().forEach((t) => t.stop());
      stream = s;
      log.usedMic = true;
      ctx = new AudioContext();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 2048;
      ctx.createMediaStreamSource(s).connect(analyser);
      const buf = new Float32Array(analyser.fftSize);
      timer = setInterval(() => {
        analyser.getFloatTimeDomainData(buf);
        let sq = 0;
        for (const v of buf) sq += v * v;
        const rms = Math.sqrt(sq / buf.length);
        const now = Date.now();
        if (room.length < QUIET_TICKS) {
          // 가장 조용했던 순간의 2.5배를 넘어야 말하는 중으로 본다(방 소음·숨소리를 빼려고)
          room.push(rms);
          floor = Math.min(0.04, Math.max(SPEAKING_RMS, Math.min(...room) * 2.5));
        }
        if (rms > floor) {
          spoke = true;
          quietSince = 0;
          paused = false;
          pending += TICK_MS;
          sample.rmsSum += rms;
          sample.rmsCount += 1;
          const hz = pitchOf(buf, ctx!.sampleRate);
          if (hz) sample.pitches.push(12 * Math.log2(hz / 100));
        } else if (spoke) {
          quietSince ||= now;
          if (!paused && now - quietSince > LONG_PAUSE_MS) {
            paused = true;
            sample.pauses += 1;
            hint("pause", "말이 길게 멈췄어요", "정리해서 말씀드리면, 같은 연결 문장을 써 보세요", "warn");
          }
        }
        sample.chars = counted + Math.max(0, letters(text.current) - base);
        if (sample.chars > seen) {
          seen = sample.chars;
          sample.speakingMs += pending;
          pending = 0;
        }
        const rate = rateOf(sample);
        const loud = loudOf(sample);
        setLive((l) => ({ ...l, rate, loud }));
        if (loud !== null && sample.rmsCount > 20 && loud < LOUD.quiet) hint("quiet", "목소리가 작아요. 조금 크게 말해 보세요", "마이크와의 거리도 확인해 보세요", "warn");
        if (sample.speakingMs < HINT_AFTER_MS) return;
        if (rate && rate > RATE.fast) hint("fast", "말이 빨라요. 조금 천천히 말해 보세요", `분당 약 ${rate}음절`, "bad");
        else if (rate && rate < RATE.slow) hint("slow", "말이 조금 느려요", `분당 약 ${rate}음절`, "warn");
      }, TICK_MS);
    }).catch(() => {});
    return () => {
      stop = true;
      clearInterval(timer);
      stream?.getTracks().forEach((t) => t.stop());
      ctx?.close().catch(() => {});
    };
    // 듣기를 시작할 때마다 새로 연다
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, listening, index]);

  // 자세: 카메라가 켜져 있는 동안 얼굴 위치를 잰다
  useEffect(() => {
    if (!active || !camera) {
      setLive((l) => ({ ...l, pose: "off", place: null }));
      return;
    }
    let stop = false;
    let timer: ReturnType<typeof setInterval> | undefined;
    let landmarker: { detectForVideo: (v: HTMLVideoElement, t: number) => { faceLandmarks: { x: number; y: number }[][] }; close: () => void } | null = null;
    setLive((l) => ({ ...l, pose: "loading" }));
    (async () => {
      try {
        const { FaceLandmarker, FilesetResolver } = await import("@mediapipe/tasks-vision");
        const files = await FilesetResolver.forVisionTasks(WASM_URL);
        const made = await FaceLandmarker.createFromOptions(files, {
          baseOptions: { modelAssetPath: FACE_MODEL },
          runningMode: "VIDEO",
          numFaces: 1,
        });
        if (stop) return made.close();
        landmarker = made;
        log.usedCamera = true;
        setLive((l) => ({ ...l, pose: "on" }));
        timer = setInterval(() => {
          const v = video.current;
          if (!v || v.readyState < 2) return;
          const sample = sampleOf(log, indexRef.current);
          const face = landmarker!.detectForVideo(v, performance.now()).faceLandmarks[0];
          sample.frames += 1;
          if (!face) {
            sample.away += 1;
            setLive((l) => ({ ...l, place: null }));
            hint("away", "얼굴이 화면에 안 보여요", "카메라 가운데에 앉아 주세요", "warn");
            return;
          }
          const nose = face[1];
          const [left, right] = [face[33], face[263]];
          const mid = { x: (left.x + right.x) / 2, y: (left.y + right.y) / 2 };
          const eyes = Math.hypot(right.x - left.x, right.y - left.y) || 1;
          const off = Math.hypot(nose.x - 0.5, nose.y - 0.45);
          const roll = (Math.atan2(right.y - left.y, right.x - left.x) * 180) / Math.PI;
          const yaw = (nose.x - mid.x) / eyes;
          const side = Math.abs(yaw) > 0.25;
          const tilt = Math.abs(roll) > 12;
          const center = off < 0.18;
          if (center && !tilt && !side) sample.front += 1;
          if (!center) sample.offCenter += 1;
          if (tilt) sample.tilted += 1;
          if (side) sample.away += 1;
          setLive((l) => ({ ...l, place: Math.min(1, off / 0.36) }));
          if (side) hint("side", "시선이 화면 밖으로 가요", "카메라를 보고 말해 보세요", "warn");
          else if (tilt) hint("tilt", "고개가 기울었어요", "어깨와 고개를 바르게 해 보세요", "warn");
          else if (!center) hint("center", "화면 가운데로 와 주세요", "얼굴이 가장자리에 있어요", "warn");
        }, POSE_MS);
      } catch {
        if (!stop) setLive((l) => ({ ...l, pose: "failed" }));
      }
    })();
    return () => {
      stop = true;
      clearInterval(timer);
      landmarker?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, camera]);

  return live;
}

export type Summary = {
  rate: number | null;
  loud: number | null;
  spread: number | null;
  pauses: number;
  front: number | null; // 0~1
  fastest: number | null; // 말이 가장 빨랐던 질문 번호(1부터)
  rates: [number, number][]; // [질문 번호(1부터), 분당 음절]
  notes: { level: Level; bold: string; text: string }[];
};

/** 결과 화면의 요약. 잰 값이 없으면 null */
export function summarize(log: CoachLog): Summary | null {
  const s = log.samples;
  if (!s.length || (!log.usedMic && !log.usedCamera)) return null;
  const all = s.reduce((a, x) => ({ chars: a.chars + x.chars, speakingMs: a.speakingMs + x.speakingMs }), { chars: 0, speakingMs: 0 });
  const rmsSum = s.reduce((a, x) => a + x.rmsSum, 0);
  const rmsCount = s.reduce((a, x) => a + x.rmsCount, 0);
  const frames = s.reduce((a, x) => a + x.frames, 0);
  const front = frames ? s.reduce((a, x) => a + x.front, 0) / frames : null;
  const rate = rateOf(all);
  const loud = rmsCount ? rmsSum / rmsCount : null;
  const sp = spread(s.flatMap((x) => x.pitches));
  const pauses = s.reduce((a, x) => a + x.pauses, 0);
  const rated = s.map((x) => [x.index, rateOf(x)] as const).filter((x): x is readonly [number, number] => x[1] !== null);
  const fastest = rated.length > 1 ? rated.reduce((a, b) => (b[1] > a[1] ? b : a))[0] + 1 : null;
  const notes: Summary["notes"] = [];
  if (rate && rate > RATE.fast) notes.push({ level: "bad", bold: fastest ? `질문 ${fastest}에서 말이 가장 빨랐어요.` : "말이 빨랐어요.", text: "어려운 질문일수록 첫 문장을 천천히 시작해 보세요." });
  else if (rate && rate < RATE.slow) notes.push({ level: "warn", bold: "말이 조금 느렸어요.", text: "답의 순서를 미리 정해 두면 막힘 없이 이어 갈 수 있어요." });
  else if (rate) notes.push({ level: "good", bold: "말 빠르기가 알맞았어요.", text: "" });
  if (pauses > 0) notes.push({ level: "warn", bold: `2초 넘게 말이 멈춘 곳이 ${pauses}번 있었어요.`, text: "\"음...\" 대신 \"정리해서 말씀드리면\" 같은 연결 문장을 준비해 두면 좋아요." });
  if (sp !== null && sp < FLAT_SEMITONES) notes.push({ level: "warn", bold: "억양이 단조로웠어요.", text: "핵심 낱말에서 목소리를 조금 올려 강조해 보세요." });
  if (front !== null) {
    const away = frames ? s.reduce((a, x) => a + x.away, 0) / frames : 0;
    if (front >= 0.7) notes.push({ level: "good", bold: "얼굴이 화면 가운데에 잘 있었어요.", text: "" });
    else if (away > 0.3) notes.push({ level: "warn", bold: "시선이 화면 밖으로 자주 갔어요.", text: "답을 떠올릴 때도 카메라 쪽을 보도록 연습해 보세요." });
    else notes.push({ level: "warn", bold: "얼굴이 가장자리에 있거나 기울어진 때가 많았어요.", text: "카메라를 눈높이에 두고 가운데에 앉아 보세요." });
  }
  return { rate, loud, spread: sp, pauses, front, fastest, rates: rated.map(([i, v]) => [i + 1, v]), notes };
}
