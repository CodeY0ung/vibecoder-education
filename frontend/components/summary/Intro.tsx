"use client";
// 면접 준비의 1분·3분 소개. 윤성혜 담당. 서버 형식은 docs/specs/api-interview.md의 POST /api/interview/intro
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { isExample } from "@/lib/mock/data";
import type { IntroLine, IntroRequest, IntroResponse, MapNode, PolishRequest, PolishResponse } from "@/lib/types";
import { LOGIN_NOTE, useSignedIn } from "../interview/signedIn";
import { chosenLine, isSentence, otherLine } from "./why";

const WAIT_MS = 45000;
const ROLE_MAX = 300;
const STORY_MAX = 1000;

const POLISH_WAIT_MS = 30000;

// 적는 중인 글과 만든 소개는 탭이나 화면을 오가도 남도록 들고 있는다. 새로고침하면 사라진다
type Notes = { role: string; story: string };
type Kept = Notes & { intro: IntroResponse | null };
const drafts = new Map<string, Kept>();
// 저장한 역할과 문제·해결은 이 브라우저에만 남긴다. 서버에는 저장하지 않는다
const storeKey = (key: string) => `vibeon-intro-notes:${key}`;
/** PDF 내보내기·불러오기(projectPdf.ts)도 이 키를 쓴다 */
export const introNotesKey = (project: MapNode) => storeKey(project.id + project.name);
function readSaved(key: string): Notes | null {
  try {
    const raw = JSON.parse(localStorage.getItem(storeKey(key)) ?? "null");
    return raw && typeof raw.role === "string" && typeof raw.story === "string" ? { role: raw.role, story: raw.story } : null;
  } catch {
    return null;
  }
}

// 예시 프로젝트에서만 회색 안내 글로 보여 주고, 예시 소개에만 넣는다. 작성 칸에는 쓰지 않는다
const EXAMPLE_NOTES: Notes = {
  role: "혼자 만든 프로젝트로, 화면과 API, 로그인, 데이터베이스 설계를 모두 맡았습니다.",
  story:
    "처음에는 정원을 먼저 세고 나서 참여를 저장했는데, 마지막 한 자리에 두 명이 동시에 누르면 둘 다 통과해 정원이 넘는 문제가 있었습니다. 행 잠금이나 인원수를 조건부로 늘리는 방법도 검토했지만, 정원 확인과 저장을 하나의 트랜잭션으로 묶고 격리 수준을 Serializable로 올려 둘 중 한 요청만 성공하게 했습니다. 다만 실패한 요청은 아직 재시도가 없어 사용자에게 오류가 보이는 한계가 남아 있습니다.",
};
const EXAMPLE_SOURCE = "예시 프로젝트의 예시 글";

const part = (n: MapNode) => ({ name: n.name, tech: n.tech, summary: n.summary, pitch: n.pitch, why: n.why ?? null });

const muted = { color: "var(--muted)", fontSize: ".92rem" } as const;
const gap = { marginTop: "1.2rem", marginBottom: ".4rem" } as const;

type Length = "one" | "three";
const LENGTHS: { key: Length; name: string }[] = [{ key: "one", name: "1분 소개" }, { key: "three", name: "3분 소개" }];

const end = (s: string) => (/[.!?。]$/.test(s.trim()) ? s.trim() : `${s.trim()}.`);
const sentences = (s: string) => s.split(/(?<=[.!?。])\s+/).map((x) => x.trim()).filter(Boolean);
const line = (text: string, purpose: string, sources: string[]): IntroLine => ({ text, purpose, sources, traced: sources.length > 0 });

/** 만들기 전에 보여 줄 예시. LLM을 부르지 않고 분석 결과를 이어 붙여서, 문장마다 출처를 정확히 안다 */
type Note = { text: string; source: string };

export function exampleIntro(project: MapNode, role?: Note, story?: Note): IntroResponse {
  const base = project.pitch?.trim() || project.summary;
  const one = sentences(base).map((text, i) =>
    line(
      text,
      i === 0
        ? "무엇을 만들었는지 한 줄로 말해 면접관의 첫인상을 정합니다."
        : "1분 소개의 흐름(만든 이유, 핵심 기술, 결과)을 이어 가며 더 묻고 싶은 지점을 남깁니다.",
      ["프로젝트 전체 · 설명"]
    )
  );
  const mine = sentences(role?.text ?? "");
  if (mine.length > 0) {
    mine.forEach((text) => one.push(line(text, "내가 한 일을 분명히 해서, 팀 프로젝트라도 무엇을 맡았는지 면접관이 바로 알게 합니다.", [role!.source])));
  } else {
    one.push(line("(확인 필요) 내가 맡은 역할은 직접 채워 주세요.", "면접관은 이 프로젝트에서 본인이 무엇을 했는지 꼭 묻습니다. 코드만으로는 알 수 없어 직접 채워야 합니다.", []));
  }
  const features = (project.children ?? []).slice(0, 4);
  const rest: IntroLine[] = [];
  if (features.length > 0) {
    rest.push(line(
      `구조를 보면 ${features.map((f) => f.name).join(", ")} 기능으로 나뉩니다.`,
      "전체 구조를 먼저 보여 줘서, 뒤에 나올 기능 설명을 어디에 놓고 들으면 되는지 알려 줍니다.",
      ["프로젝트 전체 · 기능 목록"]
    ));
  }
  if (project.why) {
    rest.push(line(
      isSentence(project.why.choice)
        ? `전체 구조를 이렇게 만든 이유는 이렇습니다. ${chosenLine(project.why.choice)} ${otherLine(project.why.alternative)}`
        : `전체는 ${project.why.choice} 방식으로 만들었고, ${end(`대안으로는 ${project.why.alternative}도 있었습니다`)}`,
      "기술 이름만이 아니라 고른 이유와 대안을 보여 줘서 \"왜 그 기술을 썼나요\" 질문에 미리 답합니다.",
      ["프로젝트 전체 · 선택·대안"]
    ));
  }
  for (const f of features) {
    const where = `기능 "${f.name}"`;
    rest.push(line(`${f.name} 기능은 ${end(f.summary)}`, "기능이 무슨 일을 하는지 쉬운 말로 설명해 비개발자 면접관도 따라오게 합니다.", [`${where} · 하는 일`]));
    if (f.why) {
      rest.push(line(
        isSentence(f.why.choice)
          ? `${chosenLine(f.why.choice)} ${otherLine(f.why.alternative)}`
          : `여기서는 ${f.why.choice} 방식을 골랐고, 대안으로는 ${end(`${f.why.alternative}도 있었습니다`)}`,
        "기술 선택의 이유와 대안을 함께 말해, 고민해서 골랐다는 것을 보여 줍니다.",
        [`${where} · 선택·대안`]
      ));
      rest.push(line(`한계도 있습니다. ${end(f.why.limit)}`, "한계를 먼저 말해 문제를 스스로 알고 있음을 보여 주고, 개선 계획 질문으로 이어지게 합니다.", [`${where} · 한계`]));
    }
  }
  const told = sentences(story?.text ?? "");
  if (told.length > 0) {
    told.forEach((text, i) => rest.push(line(
      i === 0 && !text.includes("어려웠") ? `가장 어려웠던 점을 말씀드리면, ${text}` : text,
      i === 0
        ? "3분 소개의 핵심입니다. 문제를 어떻게 찾고 풀었는지 보여 줘서 \"가장 어려웠던 점은?\" 질문에 미리 답합니다."
        : "무엇을 시도했고 결과가 어땠는지 이어 말해, 해결 과정을 스스로 설명할 수 있음을 보여 줍니다.",
      [story!.source]
    )));
  } else {
    rest.push(line(
      "(확인 필요) 가장 어려웠던 문제와 해결 과정은 직접 채워 주세요.",
      "3분 소개의 핵심인 어려웠던 점과 해결 과정은 분석만으로는 알 수 없어 본인 경험으로 채워야 합니다.",
      []
    ));
  }
  return { oneMinute: one, threeMinute: [...one, ...rest], toConfirm: [] };
}

type Tip = { line: IntroLine; left: number; top: number; above: boolean };
const TIP_WIDTH = 360;

/** 문장마다 마우스를 올리거나 키보드로 초점을 주면, 글자를 밀지 않고 위에 뜨는 근거 말풍선을 보여 준다 */
function Lines({ lines, id }: { lines: IntroLine[]; id: string }) {
  const [tip, setTip] = useState<Tip | null>(null);
  const [active, setActive] = useState(-1);

  useEffect(() => {
    if (!tip) return;
    const hide = () => { setTip(null); setActive(-1); };
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    return () => { window.removeEventListener("scroll", hide, true); window.removeEventListener("resize", hide); };
  }, [tip]);

  function show(i: number, el: HTMLElement) {
    const boxes = el.getClientRects();
    const first = boxes[0] ?? el.getBoundingClientRect();
    const last = boxes[boxes.length - 1] ?? first;
    const above = first.top > 200;
    setActive(i);
    setTip({
      line: lines[i],
      left: Math.max(8, Math.min(first.left, window.innerWidth - TIP_WIDTH - 8)),
      top: above ? first.top - 8 : last.bottom + 8,
      above,
    });
  }
  const hide = () => { setTip(null); setActive(-1); };

  return (
    <>
      <p className="pitch">
        {lines.map((l, i) => (
          <span key={i}>
            <span
              tabIndex={0}
              aria-describedby={active === i ? `${id}-tip` : undefined}
              onMouseEnter={(e) => show(i, e.currentTarget)}
              onMouseLeave={hide}
              onFocus={(e) => show(i, e.currentTarget)}
              onBlur={hide}
              style={{
                borderRadius: 4,
                cursor: "help",
                background: active === i ? "var(--mark-soft)" : undefined,
                boxShadow: active === i ? "0 0 0 2px var(--mark-soft)" : undefined,
                color: l.traced ? undefined : "var(--bad)",
              }}
            >
              {l.text}
            </span>
            {i < lines.length - 1 ? " " : ""}
          </span>
        ))}
      </p>
      {tip && (
        <div
          id={`${id}-tip`}
          role="tooltip"
          style={{
            position: "fixed",
            left: tip.left,
            top: tip.top,
            transform: tip.above ? "translateY(-100%)" : undefined,
            width: TIP_WIDTH,
            maxWidth: "calc(100vw - 16px)",
            zIndex: 50,
            pointerEvents: "none",
            background: "var(--inverse)",
            color: "var(--on-inverse)",
            borderRadius: 10,
            padding: ".75rem .9rem",
            fontSize: ".85rem",
            lineHeight: 1.6,
            boxShadow: "0 8px 24px rgb(0 0 0 / .25)",
          }}
        >
          <b style={{ display: "block", color: "var(--mark-on-inverse)", fontSize: ".8rem" }}>왜 필요한 문장인가</b>
          {tip.line.purpose || "설명이 없습니다."}
          <b style={{ display: "block", color: "var(--mark-on-inverse)", fontSize: ".8rem", marginTop: ".45rem" }}>어디서 왔나</b>
          {tip.line.traced ? tip.line.sources.join(" · ") : tip.line.sources.length > 0
            ? `${tip.line.sources.join(" · ")} (그 밖의 출처는 확인 안 됨)`
            : "출처 확인 안 됨: 분석 결과에 근거가 없어 직접 확인해야 하는 문장입니다."}
        </div>
      )}
    </>
  );
}

function Pick({ value, onChange }: { value: Length; onChange: (v: Length) => void }) {
  return (
    <div role="group" aria-label="소개 길이" style={{ display: "inline-flex", border: "2px solid var(--ink)", borderRadius: 8, overflow: "hidden", marginTop: "1.2rem" }}>
      {LENGTHS.map((l) => (
        <button
          key={l.key}
          type="button"
          aria-pressed={value === l.key}
          onClick={() => onChange(l.key)}
          style={{
            border: 0,
            borderRadius: 0,
            padding: ".4rem 1rem",
            font: "inherit",
            fontWeight: 700,
            fontSize: ".9rem",
            cursor: "pointer",
            background: value === l.key ? "var(--accent)" : "var(--paper)",
            color: value === l.key ? "var(--on-accent)" : "var(--ink)",
          }}
        >
          {l.name}
        </button>
      ))}
    </div>
  );
}

const field = { width: "100%", font: "inherit", padding: ".6rem .8rem", borderRadius: 8 } as const;

type Polish = { before: string; missing: string[] } | null;
const small = { border: "2px solid var(--ink)", borderRadius: 8, padding: ".3rem .75rem", background: "var(--paper)", color: "var(--ink)", font: "inherit", fontSize: ".85rem", fontWeight: 700, cursor: "pointer" } as const;

/** 역할이나 문제·해결을 적는 칸. AI로 다듬은 글은 같은 칸에 들어가 바로 고칠 수 있고, 되돌릴 수 있다 */
function NoteField({
  id, kind, label, help, max, rows, value, example, onChange, locked,
}: {
  id: string; kind: "role" | "story"; label: string; help: string; max: number; rows: number;
  value: string; example: string; onChange: (v: string) => void;
  /** 손님이면 AI로 다듬기를 막는다 */
  locked: boolean;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [polish, setPolish] = useState<Polish>(null);

  async function run() {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), POLISH_WAIT_MS);
    const body: PolishRequest = { field: kind, text: value.trim() };
    setBusy(true);
    setError("");
    try {
      const made = await api<PolishResponse>("/api/interview/polish", { method: "POST", body: JSON.stringify(body), signal: stop.signal });
      setPolish({ before: polish?.before ?? value, missing: made.missing });
      onChange(made.text);
    } catch (e) {
      setError(
        stop.signal.aborted
          ? "AI 응답이 시간 안에 오지 않았습니다. 잠시 후 다시 시도해 주세요."
          : e instanceof Error && e.message ? e.message : "글을 다듬지 못했습니다. 잠시 후 다시 시도해 주세요."
      );
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }

  return (
    <div>
      <label htmlFor={id} style={{ ...gap, display: "block", fontWeight: 700 }}>{label}</label>
      <p id={`${id}-help`} style={{ ...muted, marginBottom: ".3rem" }}>{help}</p>
      <textarea
        id={id}
        rows={rows}
        maxLength={max}
        value={value}
        aria-describedby={`${id}-help`}
        onChange={(e) => onChange(e.target.value)}
        placeholder={`예: ${example}`}
        style={{ ...field, outline: polish ? "3px solid var(--mark-soft)" : undefined }}
      />
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: ".5rem", marginTop: ".3rem" }}>
        {polish && <span style={{ color: "var(--good)", fontSize: ".85rem", fontWeight: 700 }}>AI가 다듬었습니다. 자유롭게 고쳐 써도 됩니다.</span>}
        <span style={{ ...muted, marginLeft: "auto", fontSize: ".8rem" }}>{value.length} / {max}</span>
        {polish && (
          <button type="button" style={small} disabled={busy} onClick={() => { onChange(polish.before); setPolish(null); }}>
            되돌리기
          </button>
        )}
        <button
          type="button"
          style={{ ...small, opacity: busy || !value.trim() || locked ? 0.45 : 1 }}
          disabled={busy || !value.trim() || locked}
          title={locked ? "로그인하면 쓸 수 있어요" : undefined}
          onClick={run}
        >
          {busy ? "다듬는 중" : polish ? "다시 다듬기" : "AI로 다듬기"}
        </button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {polish && polish.missing.length > 0 && (
        <div style={{ marginTop: ".5rem", background: "var(--bad-soft)", borderRadius: 8, padding: ".6rem .8rem", fontSize: ".88rem" }}>
          <b>더 채우면 좋은 부분</b>
          <ul style={{ color: "var(--bad)" }}>
            {polish.missing.map((m) => <li key={m}>· {m}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}

export function Intro({ project }: { project: MapNode }) {
  const key = project.id + project.name;
  const kept = drafts.get(key);
  const [role, setRole] = useState(kept?.role ?? "");
  const [story, setStory] = useState(kept?.story ?? "");
  const [intro, setIntro] = useState<IntroResponse | null>(kept?.intro ?? null);
  const [notes, setNotes] = useState<Notes | null>(null);
  const [savedAt, setSavedAt] = useState("");
  const keep = (change: Partial<Kept>) => drafts.set(key, { role, story, intro, ...drafts.get(key), ...change });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [length, setLength] = useState<Length>("one");

  // 저장한 글은 브라우저에서만 읽을 수 있어서 화면이 뜬 뒤에 읽는다
  useEffect(() => {
    const stored = readSaved(key);
    setNotes(stored);
    if (stored && !drafts.has(key)) {
      setRole(stored.role);
      setStory(stored.story);
    }
  }, [key]);

  const changed = notes !== null && (notes.role !== role || notes.story !== story);
  // 소개 만들기와 다듬기는 LLM 비용이 들어 로그인한 사람만 쓴다. 저장과 예시 소개는 손님도 쓴다
  const locked = useSignedIn() === false;
  const sample = isExample();
  const pick = (mine: string | undefined, example: string, source: string): Note | undefined =>
    mine?.trim() ? { text: mine.trim(), source } : sample ? { text: example, source: EXAMPLE_SOURCE } : undefined;
  const example = exampleIntro(
    project,
    pick(notes?.role, EXAMPLE_NOTES.role, "내가 적은 역할"),
    pick(notes?.story, EXAMPLE_NOTES.story, "내가 적은 문제·해결"),
  );

  function save() {
    const next = { role: role.trim(), story: story.trim() };
    localStorage.setItem(storeKey(key), JSON.stringify(next));
    setNotes(next);
    setRole(next.role);
    setStory(next.story);
    keep(next);
    setSavedAt(new Date().toLocaleTimeString("ko-KR", { hour: "numeric", minute: "2-digit" }));
  }

  async function make() {
    if (!notes) return;
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), WAIT_MS);
    const body: IntroRequest = { project: part(project), features: (project.children ?? []).map(part), role: notes.role, story: notes.story };
    setBusy(true);
    setError("");
    try {
      const made = await api<IntroResponse>("/api/interview/intro", { method: "POST", body: JSON.stringify(body), signal: stop.signal });
      setIntro(made);
      keep({ intro: made });
    } catch (e) {
      setError(
        stop.signal.aborted
          ? "AI 응답이 시간 안에 오지 않았습니다. 잠시 후 다시 시도해 주세요."
          : e instanceof Error && e.message ? e.message : "소개를 만들지 못했습니다. 잠시 후 다시 시도해 주세요."
      );
    } finally {
      clearTimeout(timer);
      setBusy(false);
    }
  }

  const step = { fontSize: "1.05rem", fontWeight: 800, margin: "0 0 .2rem" } as const;
  const block = { background: "var(--paper)", borderRadius: 12, padding: "1.1rem 1.3rem", margin: ".9rem 0" } as const;

  return (
    <section>
      <h2>1분 · 3분 소개</h2>
      <div style={{ background: "var(--paper)", borderLeft: "5px solid var(--mark-line)", borderRadius: 8, padding: ".8rem 1rem", margin: ".6rem 0 1.2rem" }}>
        <p><b>왜 두 가지 버전을 준비하나요?</b> 면접에서는 같은 프로젝트라도 질문의 깊이가 다릅니다.</p>
        <ol style={{ margin: ".3rem 0 .3rem 1.2rem", listStyle: "decimal" }}>
          <li>
            <b>1분 소개</b>: &ldquo;프로젝트를 간단히 소개해 주세요&rdquo;처럼 첫인상을 정하는 질문에 씁니다. 무엇을 왜 만들었는지, 내가 한 일, 핵심 기술을 짧게 전달해 면접관이 더 묻고 싶게 만드는 것이 목적입니다.
          </li>
          <li>
            <b>3분 소개</b>: &ldquo;가장 자신 있는 프로젝트를 자세히 설명해 주세요&rdquo;처럼 깊이 있는 질문에 씁니다. 구조, 기술 선택의 이유, 어려웠던 점과 해결 과정, 한계까지 말할 수 있는지를 보여 줍니다.
          </li>
        </ol>
        <p>1분 소개는 3분 소개의 앞부분이 되도록 만들어, 시간이 늘어나도 말이 끊기지 않게 준비합니다.</p>
      </div>

      <div style={block}>
      <p style={step}>1. 내 이야기 적기</p>
      <NoteField
        id="intro-role" kind="role" label="내가 맡은 역할" max={ROLE_MAX} rows={2}
        help="코드만으로는 알 수 없어서 직접 적어 주세요. 팀이었는지, 무엇을 맡았는지, 직접 한 일이 드러나면 좋습니다."
        value={role} example={sample ? EXAMPLE_NOTES.role : "혼자 만들었고 화면과 서버를 모두 맡았습니다."}
        onChange={(v) => { setRole(v); keep({ role: v }); }} locked={locked}
      />
      <NoteField
        id="intro-story" kind="story" label="어려웠던 문제와 해결 과정" max={STORY_MAX} rows={4}
        help="3분 소개의 핵심입니다. 무엇이 문제였고, 무엇을 했고, 결과가 어땠는지 적어 주세요. 비워 두면 “(확인 필요)”로 남깁니다."
        value={story} example={sample ? EXAMPLE_NOTES.story : "정원이 한 자리 남았을 때 두 명이 동시에 참여하면 둘 다 들어가는 문제가 있었습니다. 정원 확인과 저장을 한 트랜잭션으로 묶어 한 명만 성공하게 했습니다."}
        onChange={(v) => { setStory(v); keep({ story: v }); }} locked={locked}
      />
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "flex-end", gap: ".6rem", marginTop: ".8rem" }}>
        {notes && !changed && <span style={{ color: "var(--good)", fontSize: ".85rem", fontWeight: 700 }}>✓ 저장됨{savedAt ? ` (${savedAt})` : ""}</span>}
        {changed && <span style={{ color: "var(--bad)", fontSize: ".85rem", fontWeight: 700 }}>● 저장하지 않은 변경이 있습니다</span>}
        <button type="button" className="primary" onClick={save}>저장</button>
      </div>
      <p style={{ ...muted, textAlign: "right" }}>저장은 이 브라우저에만 됩니다. 서버에는 저장하지 않습니다.</p>

      </div>

      <div style={block}>
      <p style={step}>2. 소개 만들기</p>
      <div className="actions" style={{ marginTop: ".4rem" }}>
        <button className="primary" disabled={busy || !notes || locked} onClick={make}>
          {busy ? "소개를 만드는 중" : intro ? "저장한 내용으로 다시 만들기" : "저장한 내용으로 1분·3분 소개 만들기"}
        </button>
      </div>
      {locked ? (
        <p style={{ ...muted, background: "var(--mark-soft)", borderRadius: 8, padding: ".6rem .8rem" }}>
          <b style={{ color: "var(--ink)" }}>로그인하면 AI로 소개를 만들고 글을 다듬을 수 있어요.</b> {LOGIN_NOTE} 저장과 3번의 예시 소개는 로그인 없이 쓸 수 있어요.{" "}
          <a href="#/login">로그인하기</a>
        </p>
      ) : (
      <p style={muted}>
        {!notes
          ? "먼저 1번을 저장해 주세요. 비워 두고 저장해도 됩니다(그 자리는 “확인 필요”)."
          : changed
            ? "지금 고친 내용은 아직 반영되지 않습니다. 저장하면 반영됩니다."
            : "저장한 역할과 문제·해결, 분석 결과를 종합해 만듭니다. 코드는 보내지 않고, 서버는 저장하지 않습니다. 분석에 없는 내용은 “(확인 필요)”로 남깁니다."}
      </p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      </div>

      <div style={block}>
      <p style={step}>3. 소개 보기</p>
      <Pick value={length} onChange={setLength} />
      {intro ? (
        <>
          <h3 style={gap}>{length === "one" ? "1분 소개" : "3분 소개"}</h3>
          <Lines id="intro-made" lines={length === "one" ? intro.oneMinute : intro.threeMinute} />
          {intro.toConfirm.length > 0 && (
            <>
              <h3 style={gap}>확인 필요</h3>
              <p style={muted}>분석만으로는 알 수 없어 직접 채워야 하는 부분입니다.</p>
              <ul>
                {intro.toConfirm.map((c) => <li key={c}>· {c}</li>)}
              </ul>
            </>
          )}
        </>
      ) : (
        <>
          <h3 style={gap}>
            {length === "one" ? "1분 소개" : "3분 소개"}
            <span style={{ display: "inline-block", marginLeft: ".5rem", padding: "0 .55rem", borderRadius: 999, fontSize: ".75rem", fontWeight: 800, verticalAlign: ".15em", background: "var(--mark-soft)", border: "1px solid var(--mark-line)", color: "var(--ink)" }}>
              예시
            </span>
          </h3>
          <Lines id="intro-example" lines={length === "one" ? example.oneMinute : example.threeMinute} />
          <p style={{ ...muted, marginTop: ".8rem", background: "var(--soft)", borderRadius: 8, padding: ".6rem .8rem" }}>
            예시는 분석 결과와 저장한 내용을 이어 붙여 만든 글입니다. 2번에서 만들면 내 프로젝트에 맞춘 소개가 만들어집니다. 문장에 마우스를 올리면 왜 필요한 문장인지와 출처가 보입니다.
          </p>
        </>
      )}
      </div>
    </section>
  );
}
