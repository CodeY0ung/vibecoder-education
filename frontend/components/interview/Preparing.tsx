// 면접관 모드: [면접 시작] 뒤 채점 기준이 없는 질문의 '꼭 짚을 것'을 만드는 동안 보이는 대기 화면. 윤성혜 담당
import { useEffect, useState } from "react";
import { Wave } from "./look";

const TIPS = [
  "결론부터 한 문장으로 말하고, 그다음에 \"왜냐하면\"으로 이유를 붙여 보세요.",
  "\"캐시를 썼습니다\"보다 \"목록을 5분 동안 캐시에 담았습니다\"처럼 무엇을 어떻게 했는지 말해 보세요.",
  "다른 방법과 비교해서 왜 이 방법을 골랐는지 말하면 좋은 답이 됩니다.",
  "모르는 부분은 솔직하게 말하고, 어떻게 알아볼지 덧붙이세요.",
  "\"음...\" 대신 \"정리해서 말씀드리면\" 같은 연결 문장을 써 보세요.",
];
const TIP_MS = 4000;

export function Preparing({ done, total, picked, cancel }: { done: number; total: number; picked: number; cancel: () => void }) {
  const [tip, setTip] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setTip((t) => (t + 1) % TIPS.length), TIP_MS);
    return () => clearInterval(timer);
  }, []);
  const ratio = total ? (done + 0.5) / (total + 0.5) : 1;
  return (
    <section className="iv-prep" aria-live="polite">
      <div className="iv-prep-ava"><Wave on bars={5} /></div>
      <h2>면접관이 질문을 준비하고 있어요</h2>
      <p className="iv-prep-sub">보통 10초 안팎이에요. 끝나면 바로 첫 질문을 드려요.</p>
      <ol className="iv-prep-steps">
        <li data-state="done">질문 목록에서 {picked}개 고르기 <small>(지난번에 안 나온 것부터)</small></li>
        <li data-state="now">질문마다 꼭 짚을 것 만들기 <b>{done} / {total}</b></li>
      </ol>
      <div className="iv-prep-bar"><i style={{ width: `${Math.round(ratio * 100)}%` }} /></div>
      <div className="iv-prep-tip">
        <small>기다리는 동안 답변 팁</small>
        <p key={tip}>{TIPS[tip]}</p>
      </div>
      <button className="iv-btn" onClick={cancel}>취소</button>
    </section>
  );
}
