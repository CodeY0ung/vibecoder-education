// 음성 모의면접(AI 면접관이 음성으로 진행)의 규칙. 윤성혜 담당
// 음성은 lib/speech.ts(브라우저 내장 음성)를 그대로 쓴다.

/** 말을 하다가 이만큼 멈추면 답변을 마친 것으로 본다 */
export const QUIET_MS = 3000;
/** 마이크를 켠 뒤 이만큼 아무 말이 없으면 "모르겠어요"로 본다 */
export const SILENT_MS = 12000;
/** 결과를 읽어 준 뒤 다음으로 넘어가기 전에 화면을 볼 시간 */
export const LINGER_MS = 1500;

/** 이 브라우저가 음성 인식을 지원하는지 */
export function canListen(): boolean {
  if (typeof window === "undefined") return false;
  const w = window as unknown as { SpeechRecognition?: unknown; webkitSpeechRecognition?: unknown };
  return !!(w.SpeechRecognition ?? w.webkitSpeechRecognition);
}

/**
 * 말이 멈췄는지 본다. 말이 들릴 때마다 heard()를 부르면 시계를 다시 맞춘다.
 * 말이 QUIET_MS 동안 멈추거나, 처음부터 SILENT_MS 동안 말이 없으면 done을 한 번 부른다.
 */
export function watchQuiet(done: (spoke: boolean) => void, quiet = QUIET_MS, silent = SILENT_MS) {
  let spoke = false;
  let over = false;
  const fire = () => {
    if (over) return;
    over = true;
    done(spoke);
  };
  let timer = setTimeout(fire, silent);
  return {
    heard() {
      if (over) return;
      spoke = true;
      clearTimeout(timer);
      timer = setTimeout(fire, quiet);
    },
    cancel() {
      over = true;
      clearTimeout(timer);
    },
  };
}

/** 결과를 읽어 준 뒤 할 일: 빠진 핵심이 있으면 꼬리 질문을 한 번, 아니면 다음 질문이나 결과 */
export function nextStep(missing: number, followed: boolean, last: boolean): "follow" | "next" | "report" {
  if (missing > 0 && !followed) return "follow";
  return last ? "report" : "next";
}
