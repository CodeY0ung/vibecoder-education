import type { Metadata } from "next";
import "pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css";
import "@fontsource/jetbrains-mono/400.css";
import "./globals.css";

export const metadata: Metadata = {
  title: "바이브온",
  description: "내 프로젝트를 면접에서 설명할 수 있게 만드는 학습 지도",
};

const THEME_SCRIPT = `try{var d=document.documentElement,t=localStorage.getItem("vibeon-theme"),m=localStorage.getItem("vibeon-mode");if(t&&t!=="default")d.dataset.theme=t;if(m&&m!=="system")d.dataset.mode=m}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // 저장된 테마를 그리기 전에 넣어 새로고침 때 색이 깜빡이지 않게 한다
    <html lang="ko" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
