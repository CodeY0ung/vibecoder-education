"use client";
// 면접 준비의 1분·3분 소개. 윤성혜 담당. 서버 형식은 docs/specs/api-interview.md의 POST /api/interview/intro
import { useState } from "react";
import { api } from "@/lib/api";
import type { IntroRequest, IntroResponse, MapNode } from "@/lib/types";

const WAIT_MS = 45000;
const ROLE_MAX = 300;

// 탭을 오가도 만든 소개가 남도록 프로젝트별로 들고 있는다. 새로고침하면 사라진다
const saved = new Map<string, { role: string; intro: IntroResponse }>();

const part = (n: MapNode) => ({ name: n.name, tech: n.tech, summary: n.summary, pitch: n.pitch, why: n.why ?? null });

const muted = { color: "var(--muted)", fontSize: ".92rem" } as const;
const gap = { marginTop: "1.2rem", marginBottom: ".4rem" } as const;

export function Intro({ project }: { project: MapNode }) {
  const kept = saved.get(project.id + project.name);
  const [role, setRole] = useState(kept?.role ?? "");
  const [intro, setIntro] = useState<IntroResponse | null>(kept?.intro ?? null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function make() {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), WAIT_MS);
    const body: IntroRequest = { project: part(project), features: (project.children ?? []).map(part), role: role.trim() };
    setBusy(true);
    setError("");
    try {
      const made = await api<IntroResponse>("/api/interview/intro", { method: "POST", body: JSON.stringify(body), signal: stop.signal });
      setIntro(made);
      saved.set(project.id + project.name, { role, intro: made });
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
        onChange={(e) => setRole(e.target.value)}
        placeholder="예: 혼자 만들었고 화면과 서버를 모두 맡았습니다. 코드만으로는 알 수 없어서 직접 적어 주세요."
        style={{ width: "100%", font: "inherit", padding: ".6rem .8rem", borderRadius: 8 }}
      />
      <div className="actions" style={{ marginTop: ".6rem" }}>
        <button className="primary" disabled={busy} onClick={make}>
          {busy ? "소개를 만드는 중" : intro ? "다시 만들기" : "1분·3분 소개 만들기"}
        </button>
      </div>
      <p style={muted}>
        코드는 보내지 않고 분석 결과의 설명과 적은 역할만 보냅니다. 서버는 저장하지 않습니다. 분석에 없는 내용은 &ldquo;(확인 필요)&rdquo;로 남깁니다.
      </p>
      {error && <p className="error" role="alert">{error}</p>}

      {intro ? (
        <>
          <h3 style={gap}>1분 소개</h3>
          <p className="pitch">{intro.oneMinute}</p>
          <h3 style={gap}>3분 소개</h3>
          <p className="pitch">{intro.threeMinute}</p>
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
          <h3 style={gap}>분석에서 만든 1분 소개</h3>
          <p className="pitch">{project.pitch}</p>
        </>
      )}
    </section>
  );
}
