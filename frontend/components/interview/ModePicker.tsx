"use client";
// 면접관 모드 시작 화면: 화상 면접과 채팅 면접 중 하나를 고른다. 윤성혜 담당
import { Icon, Wave } from "./look";
import { LOGIN_NOTE } from "./signedIn";

export type Mode = "video" | "chat";

export function ModePicker({
  mode,
  setMode,
  counts,
  count,
  setCount,
  listenable,
  real,
  locked,
  begin,
  preparing = false,
  only,
  everything,
}: {
  mode: Mode;
  setMode: (m: Mode) => void;
  counts: number[];
  count: number;
  setCount: (n: number) => void;
  listenable: boolean;
  real: boolean;
  /** 내 프로젝트인데 로그인하지 않았으면 시작 대신 로그인 안내를 보인다 */
  locked: boolean;
  begin: () => void;
  /** 채점 기준이 없는 질문의 핵심을 만드는 중 */
  preparing?: boolean;
  /** 오답노트 질문만 연습할 때 그 질문 수. 0이면 전체에서 고른다 */
  only: number;
  everything: () => void;
}) {
  return (
    <div className="iv-pick">
      <span className="iv-chip">모의 면접</span>
      <div>
        <h1 style={{ fontSize: "clamp(1.7rem, 3.4vw, 2.2rem)", marginBottom: ".4rem" }}>어떤 방식으로 연습할까요?</h1>
        <p style={{ color: "var(--muted)" }}>분석한 내 코드에서 나온 질문으로 면접관이 묻고, 답을 듣고 바로 피드백을 드려요.</p>
      </div>

      <div className="iv-cards" role="radiogroup" aria-label="면접 방식">
        <button className="iv-card" role="radio" aria-checked={mode === "video"} disabled={!listenable} onClick={() => setMode("video")}>
          {mode === "video" && <span className="iv-check"><Icon name="check" size={15} /></span>}
          <div className="iv-thumb" style={{ background: "#1f1f24", position: "relative" }}>
            <svg viewBox="0 0 100 60" width="100%" height="100%" preserveAspectRatio="xMidYMax meet" aria-hidden="true">
              <circle cx="50" cy="30" r="9" fill="#4a4a55" />
              <path d="M30 62c0-12 9-19 20-19s20 7 20 19z" fill="#4a4a55" />
            </svg>
            <div style={{ position: "absolute", right: 10, top: 10, width: "32%", aspectRatio: "16/10", background: "#2a2a31", border: "2px solid var(--mark)", borderRadius: 8, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <Wave on className="iv-wave-sm" bars={7} />
            </div>
          </div>
          <h2><Icon name="video" /> 화상 면접 모드</h2>
          <p>실제 화상 면접처럼 면접관이 소리 내어 묻고, 나는 말로 답해요.</p>
          <ul>
            <li>내 화면을 크게, 면접관은 작은 창으로</li>
            <li>말이 끝나면 저절로 답변을 마치고 다음으로</li>
            <li>카메라는 선택이에요. 내 화면에만 보이고 저장·전송하지 않아요</li>
          </ul>
          {!listenable && <p style={{ color: "var(--bad)" }}>이 브라우저는 음성 인식을 지원하지 않아요. Chrome이나 Edge에서 쓸 수 있어요.</p>}
        </button>

        <button className="iv-card" role="radio" aria-checked={mode === "chat"} onClick={() => setMode("chat")}>
          {mode === "chat" && <span className="iv-check"><Icon name="check" size={15} /></span>}
          <div className="iv-thumb" style={{ background: "var(--soft)", padding: ".8rem", display: "flex", flexDirection: "column", gap: ".45rem", fontSize: ".75rem" }}>
            <span style={{ alignSelf: "flex-start", background: "var(--paper)", border: "1px solid var(--line)", borderRadius: "12px 12px 12px 4px", padding: ".35rem .7rem" }}>이 기능은 어떻게 만들었나요?</span>
            <span style={{ alignSelf: "flex-end", background: "var(--mark)", color: "var(--on-mark)", borderRadius: "12px 12px 4px 12px", padding: ".35rem .7rem" }}>트랜잭션으로 묶어서…</span>
            <span style={{ alignSelf: "flex-start", background: "var(--paper)", border: "1px solid var(--line)", borderRadius: "12px 12px 12px 4px", padding: ".35rem .7rem" }}>✓ 2개 짚음 · 1개 빠짐</span>
          </div>
          <h2><Icon name="chat" /> 채팅 모드</h2>
          <p>메신저처럼 글로 주고받아요. 조용한 곳에서, 답을 다듬으며 연습하기 좋아요.</p>
          <ul>
            <li>질문, 내 답, 피드백이 대화로 쌓여요</li>
            <li>꼬리 질문도 말풍선으로 이어져요</li>
            <li>마이크 없이도 쓸 수 있어요</li>
          </ul>
        </button>
      </div>

      {locked ? (
        <div className="iv-row" style={{ background: "var(--mark-soft)", borderColor: "var(--mark-line)" }}>
          <div style={{ flex: 1, minWidth: "16rem" }}>
            <b>로그인하면 내 프로젝트로 면접을 볼 수 있어요</b>
            <p style={{ color: "var(--muted)", fontSize: ".88rem", marginTop: ".2rem" }}>{LOGIN_NOTE} 예시 프로젝트는 로그인 없이 연습할 수 있어요.</p>
          </div>
          <a className="iv-go" href="#/login" style={{ textDecoration: "none" }}>로그인하기 →</a>
        </div>
      ) : (
      <div className="iv-row actions">
        {only ? (
          <>
            <b style={{ fontSize: ".95rem" }}>오답노트 질문 {only}개로 연습해요</b>
            <button className="link" style={{ fontSize: ".88rem" }} onClick={everything}>전체 질문으로 바꾸기</button>
          </>
        ) : (
          <>
            <b style={{ fontSize: ".95rem" }}>질문 수</b>
            <div className="iv-seg">
              {counts.map((n) => (
                <button key={n} aria-pressed={count === n} onClick={() => setCount(n)}>{n}개</button>
              ))}
            </div>
            <small style={{ color: "var(--muted)", fontSize: ".82rem" }}>면접 질문 목록에서 지난번에 안 나온 질문부터 골라요</small>
          </>
        )}
        <span style={{ flex: 1 }} />
        <button className="primary iv-go" onClick={begin} disabled={preparing}>{preparing ? "질문 준비 중…" : "면접 시작 →"}</button>
      </div>
      )}

      <p className="iv-fine">
        {real
          ? "AI가 답변을 읽고 핵심을 짚었는지 판정합니다. 판정은 참고용이고, 답변은 서버에 저장되지 않습니다. AI가 답하지 못하면 핵심 단어가 들어 있는지로 판정합니다."
          : "시연판은 AI가 답변을 이해하는 것이 아니라, 핵심 단어가 들어 있는지로 판정합니다."}{" "}
        음성 인식은 브라우저 제공사의 서버를 거칠 수 있습니다.
      </p>
    </div>
  );
}
