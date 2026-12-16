// 면접관 모드 화면의 모양(아이콘과 스타일). globals.css는 공통 파일이라 면접 화면 안에 둔다. 윤성혜 담당

/** 면접관 모드에서만 쓰는 스타일. iv- 로 시작하는 이름만 쓴다 */
export const CSS = `
.iv-pick { max-width: 64rem; margin: 0 auto; padding: 2.2rem 1.5rem 4rem; display: grid; gap: 1.4rem; }
.iv-chip { justify-self: start; font-size: .8rem; font-weight: 700; padding: .2rem .7rem; border-radius: 99px; background: var(--mark-soft); border: 1px solid var(--mark-line); }
.iv-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); gap: 1.1rem; }
.iv-card { position: relative; text-align: left; background: var(--paper); border: 1.5px solid var(--line); border-radius: 18px; padding: 1.2rem; display: grid; gap: .5rem; align-content: start; transition: border-color .15s, box-shadow .15s, transform .15s; }
.iv-card:hover:not(:disabled) { border-color: var(--line-strong); transform: translateY(-2px); }
.iv-card[aria-checked="true"] { border: 2px solid var(--ink); box-shadow: 0 8px 24px rgb(0 0 0 / .08); }
.iv-card:disabled { opacity: .55; cursor: not-allowed; }
.iv-card h2 { font-size: 1.2rem; display: flex; gap: .5rem; align-items: center; }
.iv-card p { color: var(--muted); font-size: .92rem; line-height: 1.55; }
.iv-card ul { padding-left: 1.1rem; font-size: .86rem; line-height: 1.8; list-style: disc; }
.iv-check { position: absolute; top: -10px; right: -10px; width: 26px; height: 26px; border-radius: 50%; background: var(--ink); color: var(--paper); display: flex; align-items: center; justify-content: center; }
.iv-thumb { height: 9.5rem; border-radius: 12px; overflow: hidden; margin-bottom: .5rem; }
.iv-row { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; background: var(--paper); border: 1px solid var(--line); border-radius: 14px; padding: .9rem 1.2rem; }
.iv-seg { display: inline-flex; border: 1px solid var(--line); border-radius: 10px; overflow: hidden; }
.iv-seg button { padding: .45rem 1rem; font-size: .92rem; }
.iv-seg button[aria-pressed="true"] { background: var(--ink); color: var(--paper); font-weight: 700; }
.iv-go { background: var(--mark); color: var(--on-mark); border: 1px solid var(--mark-line); border-radius: 12px; padding: .8rem 1.6rem; font-weight: 800; font-size: 1rem; }
.iv-go:disabled { opacity: .5; cursor: not-allowed; }
.iv-fine { color: var(--muted); font-size: .82rem; line-height: 1.6; }

.iv-video { width: 100%; background: #141417; color: #ececf0; min-height: calc(100vh - 3.6rem); padding: 1.1rem clamp(1rem, 3vw, 1.8rem) 1.4rem; display: grid; gap: 1rem; align-content: start; }
.iv-top { display: flex; align-items: center; gap: .9rem; flex-wrap: wrap; font-size: .9rem; color: #b4b4bc; font-variant-numeric: tabular-nums; }
.iv-top b { color: #fff; }
.iv-dot { width: 8px; height: 8px; border-radius: 50%; background: #e5484d; display: inline-block; margin-right: .4rem; }
.iv-prog { display: flex; gap: 5px; }
.iv-prog i { width: 2rem; height: 5px; border-radius: 3px; background: #3a3a42; }
.iv-prog i[data-on="true"] { background: var(--mark); }
.iv-light .iv-prog i { background: var(--line); }
.iv-light .iv-prog i[data-on="true"] { background: var(--ink); }
.iv-level { font-size: .78rem; font-weight: 700; padding: .12rem .6rem; border-radius: 99px; background: var(--mark); color: var(--on-mark); }
.iv-stage { position: relative; border-radius: 18px; overflow: hidden; height: clamp(22rem, 62vh, 40rem); background: radial-gradient(ellipse at 50% 38%, #4a4a55 0, #2a2a31 45%, #1d1d22 100%); }
.iv-stage video { width: 100%; height: 100%; object-fit: cover; transform: scaleX(-1); display: block; }
.iv-ghost { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: .9rem; color: #8d8d97; font-size: .9rem; }
.iv-tag { position: absolute; background: rgb(0 0 0 / .55); padding: .3rem .7rem; border-radius: 8px; font-size: .82rem; color: #f4f4f5; }
.iv-state { position: absolute; left: 1rem; top: .9rem; background: rgb(0 0 0 / .55); padding: .35rem .8rem; border-radius: 99px; font-size: .84rem; display: flex; gap: .55rem; align-items: center; color: #f4f4f5; }
.iv-state small { color: #a8a8b2; font-size: .8rem; }
.iv-pip { position: absolute; right: 1rem; top: .9rem; width: clamp(9rem, 20vw, 15rem); aspect-ratio: 16 / 10; border-radius: 14px; background: #22222a; border: 2px solid #3a3a42; display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgb(0 0 0 / .4); transition: border-color .2s; }
.iv-pip[data-on="true"] { border-color: var(--mark); }
.iv-pip .iv-tag { left: .5rem; bottom: .5rem; font-size: .75rem; }
.iv-pip .iv-say { position: absolute; right: .5rem; top: .5rem; font-size: .7rem; font-weight: 700; background: var(--mark); color: var(--on-mark); padding: .1rem .5rem; border-radius: 99px; }
.iv-wave { display: flex; gap: 5px; align-items: center; height: 3.4rem; }
.iv-wave i { width: 6px; border-radius: 3px; background: var(--mark); height: 6px; transition: height .2s; }
.iv-wave[data-on="true"] i { animation: iv-bar 1s ease-in-out infinite; }
.iv-wave-sm { height: 1rem; gap: 2px; }
.iv-wave-sm i { width: 3px; height: 4px; }
.iv-prep { max-width: 40rem; margin: 3rem auto; padding: 2.4rem 2rem; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; text-align: center; display: grid; gap: .9rem; justify-items: center; }
.iv-prep h2 { font-size: 1.3rem; }
.iv-prep-sub { color: var(--muted); font-size: .92rem; }
.iv-prep-ava { width: 4rem; height: 4rem; border-radius: 50%; background: var(--ink); display: flex; align-items: center; justify-content: center; }
.iv-prep-ava .iv-wave { height: 1.8rem; gap: 3px; }
.iv-prep-ava .iv-wave i { width: 4px; }
.iv-prep-steps { list-style: none; padding: 0; margin: .4rem 0 0; text-align: left; line-height: 2.1; font-size: .95rem; }
.iv-prep-steps li::before { display: inline-block; width: 1.3rem; }
.iv-prep-steps li[data-state="done"]::before { content: "✓"; color: #059669; font-weight: 700; }
.iv-prep-steps li[data-state="now"]::before { content: ""; width: .7rem; height: .7rem; margin-right: .6rem; border: 2px solid var(--mark); border-top-color: transparent; border-radius: 50%; animation: iv-spin .8s linear infinite; vertical-align: -1px; }
.iv-prep-steps small { color: var(--muted); }
.iv-prep-bar { width: min(100%, 26rem); height: 6px; border-radius: 99px; background: var(--line); overflow: hidden; }
.iv-prep-bar i { display: block; height: 100%; background: var(--mark); transition: width .4s; }
.iv-prep-tip { width: 100%; text-align: left; border-left: 3px solid var(--mark); background: var(--mark-soft); border-radius: 0 10px 10px 0; padding: .7rem 1rem; }
.iv-prep-tip small { font-weight: 700; font-size: .78rem; color: var(--muted); }
.iv-prep-tip p { margin: .25rem 0 0; animation: iv-fade .4s; }
@keyframes iv-spin { to { transform: rotate(360deg); } }
@keyframes iv-fade { from { opacity: 0; } to { opacity: 1; } }
.iv-setup { position: absolute; left: 50%; top: 45%; transform: translate(-50%, -50%); width: min(92%, 30rem); background: rgb(17 17 22 / .95); border: 1px solid var(--mark); border-radius: 14px; padding: 1.2rem 1.4rem; color: #eee; display: grid; gap: .6rem; z-index: 3; }
.iv-setup h2 { font-size: 1.1rem; text-align: center; margin: 0; }
.iv-setup > p { color: #aaa; font-size: .85rem; text-align: center; margin: 0 0 .3rem; }
.iv-setup-row { display: flex; align-items: center; justify-content: space-between; gap: .8rem; border: 1px solid #3a3a42; border-radius: 10px; padding: .65rem .8rem; }
.iv-setup-row[data-on="false"] { border-color: var(--mark); }
.iv-setup-row small { display: block; color: #999; font-size: .78rem; margin-top: .15rem; }
.iv-setup-row .iv-btn { white-space: nowrap; display: inline-flex; gap: .3rem; align-items: center; }
.iv-setup-ok { color: #4ade80; font-weight: 700; font-size: .85rem; white-space: nowrap; }
.iv-setup-ok::before { content: "✓ "; }
.iv-setup-err { color: #fca5a5; font-size: .82rem; margin: 0; }
.iv-setup-foot { display: flex; justify-content: space-between; align-items: center; gap: .8rem; margin-top: .3rem; }
.iv-setup-foot small { color: #888; font-size: .78rem; }
.iv-mic-hint { font-size: .85rem; color: var(--muted); background: var(--mark-soft); border-left: 3px solid var(--mark); border-radius: 0 8px 8px 0; padding: .45rem .7rem; margin: 0 0 .4rem; }
@keyframes iv-bar { 0%, 100% { height: 18%; } 50% { height: var(--h, 80%); } }
.iv-cap { position: absolute; left: 50%; transform: translateX(-50%); bottom: 1.4rem; width: min(86%, 52rem); background: rgb(0 0 0 / .7); border-radius: 12px; padding: .8rem 1.2rem; text-align: center; font-size: clamp(1rem, 1.8vw, 1.25rem); line-height: 1.5; color: #fff; }
.iv-cap small { display: block; font-size: .75rem; color: var(--mark); font-weight: 700; margin-bottom: .2rem; }
.iv-coach { position: absolute; right: 1rem; top: calc(.9rem + clamp(9rem, 20vw, 15rem) * .625 + .8rem); width: clamp(9rem, 20vw, 15rem); max-height: calc(100% - clamp(9rem, 20vw, 15rem) * .625 - 3rem); overflow: auto; background: rgb(28 28 34 / .92); border: 1px solid #3a3a42; border-radius: 14px; padding: .7rem .8rem; color: #e8e8ee; font-size: .78rem; box-shadow: 0 8px 24px rgb(0 0 0 / .4); }
.iv-coach-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: .45rem; }
.iv-coach-head small { color: #9a9aa6; }
.iv-coach p { color: #9a9aa6; margin: .4rem 0 0; line-height: 1.5; }
.iv-gauge { display: grid; grid-template-columns: 4.6rem 1fr; align-items: center; gap: .4rem; margin: .25rem 0; color: #b8b8c4; }
.iv-gauge > div { position: relative; height: 6px; border-radius: 99px; background: #3a3a42; }
.iv-gauge i { position: absolute; top: 0; bottom: 0; border-radius: 99px; background: #3f7a5a; }
.iv-gauge b { position: absolute; top: -4px; width: 3px; height: 14px; margin-left: -1.5px; border-radius: 2px; background: #fff; transition: left .3s; }
.iv-coach ul { list-style: none; margin: .5rem 0 0; padding: 0; }
.iv-coach li { position: relative; padding: .45rem 0 .45rem 1rem; border-top: 1px solid #3a3a42; line-height: 1.45; animation: appear .3s ease-out both; }
.iv-coach li::before { content: ""; position: absolute; left: 0; top: .8rem; width: .45rem; height: .45rem; border-radius: 50%; background: var(--mark); }
.iv-coach li[data-level="bad"]::before { background: #e5484d; }
.iv-coach li[data-level="good"]::before { background: #3fb27f; }
.iv-coach li small { display: block; color: #9a9aa6; font-size: .72rem; }
.iv-guide { position: absolute; left: 50%; top: 45%; width: min(34%, 18rem); aspect-ratio: 3 / 4; transform: translate(-50%, -50%); border: 2px dashed rgb(255 216 77 / .55); border-radius: 50%; pointer-events: none; }
.iv-judge { position: absolute; right: 1rem; top: calc(.9rem + clamp(9rem, 20vw, 15rem) * .625 + .8rem); bottom: 1rem; width: min(24rem, 44%); overflow: auto; background: var(--paper); color: var(--ink); border-radius: 14px; padding: 1rem; box-shadow: 0 10px 30px rgb(0 0 0 / .45); animation: appear .3s ease-out both; }
.iv-mine { display: flex; gap: .7rem; align-items: center; background: #1f1f25; border: 1px solid #2e2e36; border-radius: 12px; padding: .5rem .6rem .5rem 1rem; }
.iv-mine b { font-size: .82rem; color: #a8a8b2; white-space: nowrap; }
.iv-mine textarea { flex: 1; font: inherit; font-size: .95rem; background: transparent; color: #f4f4f5; border: 0; resize: none; outline: none; padding: .35rem 0; }
.iv-mine textarea::placeholder { color: #6f6f78; }
.iv-samples { display: flex; gap: .4rem; align-items: center; font-size: .8rem; color: #a8a8b2; flex-wrap: wrap; }
.iv-samples button { border: 1px solid #3a3a42; border-radius: 99px; padding: .25rem .7rem; color: #d4d4d8; }
.iv-bar { display: flex; justify-content: center; align-items: flex-start; gap: .7rem; flex-wrap: wrap; }
.iv-ib { display: flex; flex-direction: column; align-items: center; gap: .35rem; width: 4rem; color: #d4d4d8; font-size: .75rem; }
.iv-ib span { color: #a1a1aa; }
.iv-ib div { width: 3rem; height: 3rem; border-radius: 50%; background: #2a2a31; border: 1px solid #3a3a42; display: flex; align-items: center; justify-content: center; transition: background .15s; }
.iv-ib:hover div { background: #34343c; }
.iv-ib[aria-pressed="true"] div { background: #f4f4f5; color: #111; border-color: #f4f4f5; }
.iv-ib[aria-pressed="true"] span { color: #f4f4f5; }
.iv-ib:disabled { opacity: .4; cursor: not-allowed; }
.iv-sep { width: 1px; height: 2.5rem; background: #3a3a42; margin: .25rem .5rem 0; }
.iv-pb { height: 3rem; padding: 0 1.3rem; border-radius: 99px; display: flex; align-items: center; font-size: .92rem; font-weight: 600; background: #2a2a31; border: 1px solid #3a3a42; color: #e4e4e7; white-space: nowrap; }
.iv-pb:disabled { opacity: .45; cursor: not-allowed; }
.iv-pb[data-kind="go"] { background: var(--mark); border-color: var(--mark); color: var(--on-mark); font-weight: 800; }
.iv-pb[data-kind="end"] { background: transparent; border-color: #e5484d; color: #ff8a8a; }
.iv-note { text-align: center; color: #ffb4a8; font-size: .85rem; }

.iv-chat { width: 100%; display: flex; flex-direction: column; height: calc(100vh - 3.6rem); background: var(--soft); }
.iv-head { background: var(--paper); border-bottom: 1px solid var(--line); padding: .75rem clamp(1rem, 3vw, 1.8rem); display: flex; align-items: center; gap: .8rem; flex-wrap: wrap; }
.iv-head small { display: block; color: var(--muted); font-size: .78rem; }
.iv-ava { width: 2.3rem; height: 2.3rem; border-radius: 50%; background: var(--inverse); display: flex; align-items: center; justify-content: center; flex: none; }
.iv-ava .iv-wave { height: 1.1rem; gap: 2px; }
.iv-ava .iv-wave i { width: 3px; }
.iv-feed { flex: 1; overflow: auto; padding: 1.3rem clamp(1rem, 3vw, 1.8rem); display: flex; flex-direction: column; gap: .85rem; }
.iv-sys { align-self: center; font-size: .78rem; color: var(--muted); background: var(--paper); border: 1px solid var(--line); border-radius: 99px; padding: .2rem .8rem; }
.iv-m { display: flex; gap: .6rem; align-items: flex-end; max-width: min(46rem, 80%); animation: appear .25s ease-out both; }
.iv-m[data-me="true"] { align-self: flex-end; flex-direction: row-reverse; }
.iv-b { background: var(--paper); border: 1px solid var(--line); border-radius: 18px 18px 18px 6px; padding: .7rem 1rem; line-height: 1.6; white-space: pre-wrap; }
.iv-m[data-me="true"] .iv-b { background: var(--mark); color: var(--on-mark); border-color: var(--mark-line); border-radius: 18px 18px 6px 18px; }
.iv-b .iv-level { margin-right: .4rem; font-size: .72rem; }
.iv-fb { background: var(--paper); border: 1px solid var(--line); border-radius: 18px 18px 18px 6px; padding: 1rem; width: min(40rem, 100%); }
.iv-typing { display: inline-flex; gap: 4px; }
.iv-typing i { width: 7px; height: 7px; border-radius: 50%; background: var(--muted); animation: pulse 1s ease-in-out infinite; }
.iv-typing i:nth-child(2) { animation-delay: .2s; }
.iv-typing i:nth-child(3) { animation-delay: .4s; }
.iv-in { background: var(--paper); border-top: 1px solid var(--line); padding: .8rem clamp(1rem, 3vw, 1.8rem) 1rem; display: grid; gap: .55rem; }
.iv-in .iv-samples { color: var(--muted); }
.iv-in .iv-samples button { border-color: var(--line); color: var(--ink); background: var(--paper); }
.iv-box { display: flex; gap: .5rem; align-items: flex-end; border: 1.5px solid var(--ink); border-radius: 16px; padding: .45rem .45rem .45rem 1rem; background: var(--paper); }
.iv-box textarea { flex: 1; font: inherit; border: 0; outline: none; resize: none; background: transparent; padding: .45rem 0; max-height: 9rem; }
.iv-box:has(textarea:disabled) { border-color: var(--line); }
.iv-btn { border: 1px solid var(--line); background: var(--paper); border-radius: 10px; padding: .55rem .95rem; font-size: .9rem; font-weight: 600; white-space: nowrap; }
.iv-btn:disabled { opacity: .45; cursor: not-allowed; }
.iv-btn[data-kind="send"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.iv-btn[data-kind="go"] { background: var(--mark); color: var(--on-mark); border-color: var(--mark-line); }
.iv-icon { width: 2.4rem; height: 2.4rem; border-radius: 10px; display: flex; align-items: center; justify-content: center; color: var(--muted); }
.iv-icon[aria-pressed="true"] { background: var(--bad-soft); color: var(--bad); }

.iv-points { display: grid; gap: .45rem; margin: .7rem 0; }
ul.iv-points > li { border-radius: 8px; padding: .55rem .8rem; font-size: .9rem; border-left: 3px solid var(--bad); background: var(--bad-soft); line-height: 1.55; }
ul.iv-points > li[data-hit="true"] { border-left-color: var(--good); background: color-mix(in srgb, var(--good) 10%, var(--paper)); }
ul.iv-points > li[data-verdict="mentioned"] { border-left-color: var(--mark-line); background: var(--mark-soft); }
ul.iv-points > li p { font-size: .84rem; color: var(--muted); margin-top: .15rem; }
details.iv-more { font-size: .88rem; background: none; padding: 0; }
.iv-more summary { cursor: pointer; font-weight: 700; }
.iv-more p { margin-top: .4rem; background: var(--mark-soft); border-radius: 8px; padding: .6rem .8rem; line-height: 1.6; }

.iv-report { max-width: 56rem; margin: 0 auto; padding: 2.2rem 1.5rem 4rem; display: grid; gap: 1.2rem; }
.iv-score { display: flex; gap: 1.4rem; align-items: center; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 1.3rem 1.5rem; flex-wrap: wrap; }
.iv-score big { font-size: 2.6rem; font-weight: 800; line-height: 1; font-variant-numeric: tabular-nums; }
.iv-meter { flex: 1; min-width: 12rem; height: 10px; border-radius: 99px; background: var(--soft); overflow: hidden; }
.iv-meter i { display: block; height: 100%; background: var(--mark); border-radius: 99px; animation: grow .6s ease-out both; transform-origin: left; }
.iv-res { display: grid; gap: .7rem; }
.iv-res li { background: var(--paper); border: 1px solid var(--line); border-radius: 14px; padding: 1rem 1.2rem; display: grid; gap: .35rem; }
.iv-res h3 { font-size: 1.02rem; line-height: 1.5; }
.iv-res .iv-meta { display: flex; gap: .6rem; align-items: center; flex-wrap: wrap; font-size: .85rem; color: var(--muted); }
`;

type IconName = "mic" | "camera" | "captions" | "replay" | "sound" | "muted" | "check" | "send" | "video" | "chat";

const PATHS: Record<IconName, React.ReactNode> = {
  mic: (
    <>
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
    </>
  ),
  camera: (
    <>
      <rect x="3" y="6" width="13" height="12" rx="2" />
      <path d="M16 10l5-3v10l-5-3z" />
    </>
  ),
  captions: (
    <>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="M10 10.5a2 2 0 1 0 0 3M16 10.5a2 2 0 1 0 0 3" />
    </>
  ),
  replay: <path d="M4 12a8 8 0 1 0 2.3-5.6M4 4v4h4" />,
  sound: (
    <>
      <path d="M4 9v6h4l5 4V5L8 9z" />
      <path d="M17 9a4 4 0 0 1 0 6" />
    </>
  ),
  muted: (
    <>
      <path d="M4 9v6h4l5 4V5L8 9z" />
      <path d="M17 10l4 4M21 10l-4 4" />
    </>
  ),
  check: <path d="M5 12l5 5 9-10" />,
  send: <path d="M12 19V5M6 11l6-6 6 6" />,
  video: (
    <>
      <rect x="3" y="6" width="13" height="12" rx="2" />
      <path d="M16 10l5-3v10l-5-3z" />
    </>
  ),
  chat: <path d="M4 5h16v11H9l-5 4z" />,
};

/** 한 가지 색의 선 아이콘 */
export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[name]}
    </svg>
  );
}

const HEIGHTS = ["35%", "65%", "95%", "70%", "100%", "60%", "85%", "45%", "30%"];

/** AI 면접관: 말하는 동안 막대가 움직이는 음성 파형 */
export function Wave({ on, bars = 9, className = "" }: { on: boolean; bars?: number; className?: string }) {
  return (
    <span className={"iv-wave " + className} data-on={on} aria-hidden="true">
      {HEIGHTS.slice(0, bars).map((h, i) => (
        <i key={i} style={{ "--h": h, animationDelay: i * 0.09 + "s" } as React.CSSProperties} />
      ))}
    </span>
  );
}
