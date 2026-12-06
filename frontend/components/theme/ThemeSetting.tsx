"use client";

import { useEffect, useRef, useState } from "react";

const THEMES = [
  { id: "default", name: "기본" },
  { id: "forest", name: "숲" },
  { id: "wine", name: "와인" },
  { id: "mustard", name: "머스터드" },
  { id: "plum", name: "자두" },
  { id: "lime", name: "라임" },
  { id: "orange", name: "오렌지" },
  { id: "mocha", name: "모카" },
  { id: "olive", name: "올리브" },
  { id: "cherry", name: "체리" },
];
const MODES = [
  { id: "system", name: "시스템 설정" },
  { id: "light", name: "밝게" },
  { id: "dark", name: "어둡게" },
];
export const THEME_KEY = "vibeon-theme";
export const MODE_KEY = "vibeon-mode";

// 기본값은 속성을 지워 CSS의 기본 색과 시스템 밝기를 따르게 한다
function apply(key: "theme" | "mode", value: string, fallback: string) {
  const root = document.documentElement;
  if (value === fallback) delete root.dataset[key];
  else root.dataset[key] = value;
}

export function ThemeSetting() {
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useState("default");
  const [mode, setMode] = useState("system");
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setTheme(localStorage.getItem(THEME_KEY) ?? "default");
    setMode(localStorage.getItem(MODE_KEY) ?? "system");
  }, []);

  useEffect(() => {
    if (!open) return;
    const close = (e: Event) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !box.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", close);
    document.addEventListener("mousedown", close);
    return () => {
      document.removeEventListener("keydown", close);
      document.removeEventListener("mousedown", close);
    };
  }, [open]);

  function pickTheme(id: string) {
    setTheme(id);
    localStorage.setItem(THEME_KEY, id);
    apply("theme", id, "default");
  }

  function pickMode(id: string) {
    setMode(id);
    localStorage.setItem(MODE_KEY, id);
    apply("mode", id, "system");
  }

  return (
    <div className="theme-set" ref={box}>
      <button type="button" aria-expanded={open} aria-controls="theme-pop" onClick={() => setOpen(!open)}>
        <i aria-hidden="true" /> 화면 설정
      </button>
      {open && (
        <div id="theme-pop" className="theme-pop">
          <fieldset>
            <legend>테마</legend>
            {THEMES.map((t) => (
              <label key={t.id} data-theme-swatch={t.id}>
                <input type="radio" name="theme" checked={theme === t.id} onChange={() => pickTheme(t.id)} />
                {t.name}
              </label>
            ))}
          </fieldset>
          <fieldset>
            <legend>밝기</legend>
            {MODES.map((m) => (
              <label key={m.id}>
                <input type="radio" name="mode" checked={mode === m.id} onChange={() => pickMode(m.id)} />
                {m.name}
              </label>
            ))}
          </fieldset>
          <p className="hint">고른 설정은 이 브라우저에 저장돼요. PDF는 늘 밝게 저장돼요.</p>
        </div>
      )}
    </div>
  );
}
