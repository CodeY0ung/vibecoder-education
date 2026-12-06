"use client";

import { useRef, useState } from "react";

export function BugReport() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [text, setText] = useState("");
  const [sent, setSent] = useState(false);
  const [where, setWhere] = useState("");

  function open() {
    setWhere(window.location.hash || "#/ (시작 화면)");
    setSent(false);
    dialog.current?.showModal();
  }

  return (
    <>
      <button type="button" className="head-bug" onClick={open}>버그 알리기</button>
      <dialog ref={dialog} className="confirm bug" aria-labelledby="bug-title">
        {sent ? (
          <>
            <h2 id="bug-title">접수했어요</h2>
            {/* shortcut: 받을 곳(백엔드 저장, 이메일, GitHub Issues)이 정해지면 실제로 전송 */}
            <p>받을 곳이 정해지기 전이라 아직 팀에 전달되지는 않습니다.</p>
            <button type="button" className="primary" onClick={() => dialog.current?.close()}>닫기</button>
          </>
        ) : (
          <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) setSent(true); }}>
            <h2 id="bug-title">버그 알리기</h2>
            <label htmlFor="bug-text">어떤 일이 있었는지 적어 주세요</label>
            <textarea id="bug-text" className="field" rows={5} value={text} onChange={(e) => setText(e.target.value)} />
            <p className="hint">함께 보내는 정보: 지금 보던 화면 {where}</p>
            <div className="row">
              <button type="button" className="cancel" onClick={() => dialog.current?.close()}>취소</button>
              <button type="submit" className="primary" disabled={!text.trim()}>보내기</button>
            </div>
          </form>
        )}
      </dialog>
    </>
  );
}
