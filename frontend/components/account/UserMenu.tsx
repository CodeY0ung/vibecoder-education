"use client";

import { useRef, useState } from "react";
import type { User } from "./Login";

export function UserMenu({ user, onLogout, onLeave }: { user: User; onLogout: () => void; onLeave: () => void }) {
  const [open, setOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);

  return (
    <div className="user-menu">
      <button type="button" className="head-login" aria-expanded={open} onClick={() => setOpen(!open)}>
        {user.nickname}
      </button>
      {open && (
        <ul className="user-pop">
          <li><small>{user.provider} 계정</small></li>
          {user.admin && <li><a href="#/admin" onClick={() => setOpen(false)}>관리자 페이지</a></li>}
          {/* 로그아웃해도 화면의 분석 결과를 지울지는 팀 미결, 지금은 그대로 둔다 */}
          <li><button type="button" onClick={() => { setOpen(false); onLogout(); }}>로그아웃</button></li>
          <li><button type="button" className="danger" onClick={() => { setOpen(false); dialog.current?.showModal(); }}>탈퇴하기</button></li>
        </ul>
      )}
      <dialog ref={dialog} className="confirm" aria-labelledby="withdraw-title">
        <h2 id="withdraw-title">탈퇴하면 계정 정보가 삭제됩니다</h2>
        <p>되돌릴 수 없습니다. 분석 결과는 원래 서버에 남지 않습니다.</p>
        <div className="row">
          <button type="button" className="cancel" onClick={() => dialog.current?.close()}>취소</button>
          <button type="button" className="primary danger-fill" onClick={() => { dialog.current?.close(); onLeave(); }}>탈퇴하기</button>
        </div>
      </dialog>
    </div>
  );
}
