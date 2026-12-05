"use client";

import { useEffect, useState } from "react";
import { replayTour } from "./Tour";

const STEPS = [
  "파일 구조 읽는 중",
  "큰 영역으로 나누는 중",
  "영역 사이의 연결 찾는 중",
  "면접 질문 만드는 중",
];

export function Start({ onDone }: { onDone: () => void }) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState("");
  const [step, setStep] = useState(-1);

  useEffect(() => {
    if (step < 0) return;
    const t = setTimeout(() => (step < STEPS.length - 1 ? setStep(step + 1) : onDone()), 650);
    return () => clearTimeout(t);
  }, [step, onDone]);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!/^(https?:\/\/)?github\.com\/[\w.-]+\/[\w.-]+\/?$/.test(url.trim())) {
      setError("github.com/아이디/저장소 형식으로 입력하세요.");
      return;
    }
    setError("");
    setStep(0);
  }

  return (
    <main className="start">
      <div className="start-copy">
        <h1>
          내가 만든 프로젝트,
          <br />
          코드 한 줄까지 설명하기
        </h1>
        <p>
          저장소를 넣으면 전체 구조를 지도로 보여줍니다. 큰 덩어리부터 눌러 내려가며, 단계마다 면접관이 물을 질문에
          답해 보세요.
        </p>

        {step < 0 ? (
          <>
            <form onSubmit={submit} noValidate>
              <label htmlFor="repo">GitHub 저장소 주소</label>
              <div className="row">
                <input
                  id="repo"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="github.com/me/my-project"
                  aria-invalid={!!error}
                />
                <button className="primary" type="submit">
                  분석하기
                </button>
              </div>
              {error && <p className="error" role="alert">{error}</p>}
            </form>
            <button className="link" onClick={() => setStep(0)}>
              예시 프로젝트로 둘러보기
            </button>
            <button className="link tour-link" onClick={replayTour}>
              튜토리얼 보기
            </button>
            <p className="notice">
              지금은 시연용 화면입니다. 실제 분석은 하지 않으며, 어떤 주소를 넣어도 예시 프로젝트 “모여봐”가 열립니다.
            </p>
          </>
        ) : (
          <ol className="progress" aria-live="polite">
            {STEPS.map((s, i) => (
              <li key={s} data-state={i < step ? "done" : i === step ? "now" : "wait"}>
                {s}
              </li>
            ))}
          </ol>
        )}
      </div>

      <div className="strata" aria-hidden="true">
        <div>전체 구조</div>
        <div>영역</div>
        <div>기능과 코드</div>
      </div>
    </main>
  );
}
