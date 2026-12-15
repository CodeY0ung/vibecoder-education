// 면접의 AI 기능(판정, 소개 만들기, 다듬기, 비교)은 로그인한 사람만 쓴다. 윤성혜 담당
// 로그인 상태는 App.tsx(공통)가 갖고 있어서, 면접 화면은 /api/me로 직접 확인한다.
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Me } from "@/lib/types";

// 카드마다 묻지 않게 한 번 물은 답을 같이 쓴다. 로그인·로그아웃은 페이지를 새로 열 때 다시 확인된다
let asked: Promise<boolean> | null = null;
const ask = () =>
  (asked ??= api<Me>("/api/me").then(
    () => true,
    () => {
      asked = null; // 손님이거나 서버에 닿지 않으면 다음 화면에서 다시 묻는다
      return false;
    }
  ));

/** 로그인했으면 true, 손님이면 false, 아직 모르면 null */
export function useSignedIn(): boolean | null {
  const [signed, setSigned] = useState<boolean | null>(null);
  useEffect(() => {
    let live = true;
    void ask().then((yes) => live && setSigned(yes));
    return () => {
      live = false;
    };
  }, []);
  return signed;
}

export const LOGIN_NOTE = "AI 기능은 비용이 들어 로그인한 분만 쓸 수 있어요.";
