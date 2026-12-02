/* 브라우저 내장 음성 기능만 사용한다. */

type Recognition = {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> }) => void;
  onerror: (e: { error: string }) => void;
  onend: () => void;
  start: () => void;
  abort: () => void;
};

export function createRecognition(): Recognition | null {
  const w = window as unknown as { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };
  const R = w.SpeechRecognition ?? w.webkitSpeechRecognition;
  return R ? new R() : null;
}

/**
 * 문장을 읽고 끝나면 done을 부른다. 소리를 껐거나 읽을 수 없으면
 * 글 길이에 맞춘 시간만큼 기다린다. 돌려주는 함수는 취소용.
 */
export function narrate(text: string, muted: boolean, done: () => void): () => void {
  let over = false;
  let timer: ReturnType<typeof setTimeout>;
  const finish = () => {
    if (over) return;
    over = true;
    clearTimeout(timer);
    done();
  };
  const readingTime = 1500 + text.length * 90;
  const synth = window.speechSynthesis;

  if (muted || !synth) {
    timer = setTimeout(finish, readingTime);
  } else {
    const u = new SpeechSynthesisUtterance(text.replace(/N\+1/g, "엔 플러스 일"));
    u.lang = "ko-KR";
    u.rate = 1.05;
    u.onend = finish;
    u.onerror = () => {
      clearTimeout(timer);
      timer = setTimeout(finish, readingTime);
    };
    // 일부 브라우저는 onend를 빠뜨린다.
    timer = setTimeout(finish, 8000 + text.length * 300);
    synth.cancel();
    synth.speak(u);
  }

  return () => {
    over = true;
    clearTimeout(timer);
    synth?.cancel();
  };
}
