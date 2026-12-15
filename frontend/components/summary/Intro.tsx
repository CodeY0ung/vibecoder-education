"use client";
// 면접 준비의 1분·3분 소개. 윤성혜 담당. 서버 형식은 docs/specs/api-interview.md의 POST /api/interview/intro
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { IntroLine, IntroRequest, IntroResponse, MapNode } from "@/lib/types";

const WAIT_MS = 45000;
const ROLE_MAX = 300;
const STORY_MAX = 1000;

// 탭이나 화면을 오가도 적은 내용과 만든 소개가 남도록 프로젝트별로 들고 있는다. 새로고침하면 사라진다
type Kept = { role: string; story: string; intro: IntroResponse | null };
const saved = new Map<string, Kept>();

const part = (n: MapNode) => ({ name: n.name, tech: n.tech, summary: n.summary, pitch: n.pitch, why: n.why ?? null });

const muted = { color: "var(--muted)", fontSize: ".92rem" } as const;
const gap = { marginTop: "1.2rem", marginBottom: ".4rem" } as const;

type Length = "one" | "three";
const LENGTHS: { key: Length; name: string }[] = [{ key: "one", name: "1분 소개" }, { key: "three", name: "3분 소개" }];

const end = (s: string) => (/[.!?。]$/.test(s.trim()) ? s.trim() : `${s.trim()}.`);
const sentences = (s: string) => s.split(/(?<=[.!?。])\s+/).map((x) => x.trim()).filter(Boolean);
const line = (text: string, purpose: string, sources: string[]): IntroLine => ({ text, purpose, sources, traced: sources.length > 0 });

/** 만들기 전에 보여 줄 예시. LLM을 부르지 않고 분석 결과를 이어 붙여서, 문장마다 출처를 정확히 안다 */
export function exampleIntro(project: MapNode, story = ""): IntroResponse {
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
      `전체는 ${project.why.choice} 방식으로 만들었고, ${end(`대안으로는 ${project.why.alternative}도 있었습니다`)}`,
      "기술 이름만이 아니라 고른 이유와 대안을 보여 줘서 \"왜 그 기술을 썼나요\" 질문에 미리 답합니다.",
      ["프로젝트 전체 · 선택·대안"]
    ));
  }
  for (const f of features) {
    const where = `기능 "${f.name}"`;
    rest.push(line(`${f.name} 기능은 ${end(f.summary)}`, "기능이 무슨 일을 하는지 쉬운 말로 설명해 비개발자 면접관도 따라오게 합니다.", [`${where} · 하는 일`]));
    if (f.why) {
      rest.push(line(
        `여기서는 ${f.why.choice} 방식을 골랐고, 대안으로는 ${end(`${f.why.alternative}도 있었습니다`)}`,
        "기술 선택의 이유와 대안을 함께 말해, 고민해서 골랐다는 것을 보여 줍니다.",
        [`${where} · 선택·대안`]
      ));
      rest.push(line(`한계도 있습니다. ${end(f.why.limit)}`, "한계를 먼저 말해 문제를 스스로 알고 있음을 보여 주고, 개선 계획 질문으로 이어지게 합니다.", [`${where} · 한계`]));
    }
  }
  const told = sentences(story.trim());
  if (told.length > 0) {
    told.forEach((text, i) => rest.push(line(
      i === 0 ? `가장 어려웠던 점을 말씀드리면, ${text}` : text,
      i === 0
        ? "3분 소개의 핵심입니다. 문제를 어떻게 찾고 풀었는지 보여 줘서 \"가장 어려웠던 점은?\" 질문에 미리 답합니다."
        : "무엇을 시도했고 결과가 어땠는지 이어 말해, 해결 과정을 스스로 설명할 수 있음을 보여 줍니다.",
      ["내가 적은 문제·해결"]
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

export function Intro({ project }: { project: MapNode }) {
  const key = project.id + project.name;
  const kept = saved.get(key);
  const [role, setRole] = useState(kept?.role ?? "");
  const [story, setStory] = useState(kept?.story ?? "");
  const [intro, setIntro] = useState<IntroResponse | null>(kept?.intro ?? null);
  const keep = (change: Partial<Kept>) =>
    saved.set(key, { role, story, intro, ...saved.get(key), ...change });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [length, setLength] = useState<Length>("one");

  const example = exampleIntro(project, story);

  async function make() {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), WAIT_MS);
    const body: IntroRequest = { project: part(project), features: (project.children ?? []).map(part), role: role.trim(), story: story.trim() };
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

  return (
    <section>
      <h2>1분 · 3분 소개</h2>
      <details>
        <summary>왜 두 가지 버전이 필요한가요?</summary>
        <p>면접에서는 같은 프로젝트라도 질문의 깊이가 다릅니다.</p>
        <ul>
          <li>
            <b>1분 소개</b>: &ldquo;프로젝트를 간단히 소개해 주세요&rdquo;처럼 첫인상을 정하는 질문에 씁니다. 무엇을 왜 만들었는지, 내가 한 일, 핵심 기술을 짧게 전달해 면접관이 더 묻고 싶게 만드는 것이 목적입니다.
          </li>
          <li>
            <b>3분 소개</b>: &ldquo;가장 자신 있는 프로젝트를 자세히 설명해 주세요&rdquo;처럼 깊이 있는 질문에 씁니다. 구조, 기술 선택의 이유, 어려웠던 점과 해결 과정, 한계까지 말할 수 있는지를 보여 줍니다.
          </li>
        </ul>
        <p>1분 소개는 3분 소개의 앞부분이 되도록 만들어, 시간이 늘어나도 말이 끊기지 않게 준비합니다.</p>
      </details>

      <label htmlFor="intro-role" style={{ ...gap, display: "block", fontWeight: 700 }}>내가 맡은 역할</label>
      <textarea
        id="intro-role"
        rows={2}
        maxLength={ROLE_MAX}
        value={role}
        onChange={(e) => { setRole(e.target.value); keep({ role: e.target.value }); }}
        placeholder="예: 혼자 만들었고 화면과 서버를 모두 맡았습니다. 코드만으로는 알 수 없어서 직접 적어 주세요."
        style={{ width: "100%", font: "inherit", padding: ".6rem .8rem", borderRadius: 8 }}
      />
      <label htmlFor="intro-story" style={{ ...gap, display: "block", fontWeight: 700 }}>어려웠던 문제와 해결 과정</label>
      <p id="intro-story-help" style={{ ...muted, marginBottom: ".3rem" }}>
        3분 소개의 핵심입니다. 무엇이 문제였고, 무엇을 했고, 결과가 어땠는지 적어 주세요. 비워 두면 &ldquo;(확인 필요)&rdquo;로 남깁니다.
      </p>
      <textarea
        id="intro-story"
        rows={4}
        maxLength={STORY_MAX}
        value={story}
        aria-describedby="intro-story-help"
        onChange={(e) => { setStory(e.target.value); keep({ story: e.target.value }); }}
        placeholder="예: 정원이 한 자리 남았을 때 두 명이 동시에 참여하면 둘 다 들어가는 문제가 있었습니다. 정원 확인과 저장을 한 트랜잭션으로 묶어 한 명만 성공하게 했습니다."
        style={{ width: "100%", font: "inherit", padding: ".6rem .8rem", borderRadius: 8 }}
      />
      <p style={{ ...muted, textAlign: "right", fontSize: ".8rem" }}>{story.length} / {STORY_MAX}</p>
      <div className="actions" style={{ marginTop: ".6rem" }}>
        <button className="primary" disabled={busy} onClick={make}>
          {busy ? "소개를 만드는 중" : intro ? "다시 만들기" : "1분·3분 소개 만들기"}
        </button>
      </div>
      <p style={muted}>
        코드는 보내지 않고 분석 결과의 설명과 적은 역할, 문제와 해결 과정만 보냅니다. 서버는 저장하지 않습니다. 분석에 없는 내용은 &ldquo;(확인 필요)&rdquo;로 남깁니다.
      </p>
      {error && <p className="error" role="alert">{error}</p>}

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
            예시는 분석 결과를 이어 붙여 만든 글입니다. 역할을 적고 만들면 내 프로젝트에 맞춘 소개가 만들어집니다. 문장에 마우스를 올리면 왜 필요한 문장인지와 출처가 보입니다.
          </p>
        </>
      )}
    </section>
  );
}
