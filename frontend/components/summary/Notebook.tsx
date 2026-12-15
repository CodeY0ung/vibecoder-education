"use client";
// 면접 준비 [오답노트]: 면접에서 놓친 질문을 다시 보고 그 질문만 연습한다. 윤성혜 담당
import { useEffect, useState } from "react";
import { LEVEL_NAMES } from "../interview/levels";
import { practiceNotes, readNotes, removeNote, updateNote, type Note } from "../interview/notebook";

const card = { background: "var(--paper)", border: "1px solid var(--line)", borderRadius: 14, padding: "1rem 1.2rem", marginTop: ".8rem" } as const;
const muted = { color: "var(--muted)", fontSize: ".85rem" } as const;
const chip = (on: boolean) =>
  ({
    border: "1px solid var(--line)", borderRadius: 99, padding: ".25rem .8rem", fontSize: ".85rem",
    background: on ? "var(--ink)" : "var(--paper)", color: on ? "var(--paper)" : "var(--ink)", fontWeight: on ? 700 : 400,
  }) as const;
const small = { border: "1px solid var(--line)", background: "var(--paper)", borderRadius: 8, padding: ".45rem .85rem", fontSize: ".88rem", fontWeight: 600 } as const;
const badge = { fontSize: ".75rem", fontWeight: 700, padding: ".1rem .55rem", borderRadius: 99, background: "var(--mark-soft)", border: "1px solid var(--mark-line)" } as const;
const day = (iso: string) => new Date(iso).toLocaleDateString("ko-KR", { month: "long", day: "numeric" });

function Card({ note, open, toggle, go, canPractice, change }: {
  note: Note; open: boolean; toggle: () => void; go: (path: string[]) => void; canPractice: boolean; change: () => void;
}) {
  const [memo, setMemo] = useState(note.memo);
  useEffect(() => setMemo(note.memo), [note.memo]);

  return (
    <li style={card} id={`note-${note.id}`}>
      <div style={{ display: "flex", alignItems: "center", gap: ".5rem", flexWrap: "wrap", ...muted }}>
        {note.level && <span style={{ ...badge, color: "var(--ink)" }}>{LEVEL_NAMES[note.level]}</span>}
        <span>{note.where}</span>
        {note.misses > 0 && <span>· 놓친 횟수 {note.misses}번</span>}
        <span>· 마지막 {day(note.last)}</span>
        {note.solved && <b style={{ color: "var(--good)" }}>· 해결함</b>}
      </div>
      <button
        type="button"
        aria-expanded={open}
        onClick={toggle}
        style={{ display: "flex", width: "100%", textAlign: "left", gap: ".6rem", alignItems: "baseline", margin: ".4rem 0 0", fontSize: "1.02rem", fontWeight: 700, lineHeight: 1.5 }}
      >
        <span style={{ flex: 1 }}>{note.question}</span>
        <span aria-hidden="true" style={{ ...muted, fontWeight: 400 }}>{open ? "접기 ▴" : "펼치기 ▾"}</span>
      </button>

      {open && (
        <>
          <dl style={{ display: "grid", gridTemplateColumns: "minmax(6rem, 8rem) 1fr", gap: ".6rem 1rem", marginTop: ".8rem", fontSize: ".93rem", lineHeight: 1.6 }}>
            <dt style={{ color: "var(--muted)", fontWeight: 600 }}>내 답변</dt>
            <dd style={{ margin: 0 }}>{note.said || "답하지 않았습니다."}</dd>
            {note.missing.length > 0 && (
              <>
                <dt style={{ color: "var(--muted)", fontWeight: 600 }}>빠진 핵심</dt>
                <dd style={{ margin: 0, display: "grid", gap: ".35rem" }}>
                  {note.missing.map((m) => (
                    <div key={m.label} style={{ background: "var(--bad-soft)", borderLeft: "3px solid var(--bad)", borderRadius: 6, padding: ".3rem .6rem" }}>
                      <b>{m.label}</b> · {m.why}
                    </div>
                  ))}
                </dd>
              </>
            )}
            <dt style={{ color: "var(--muted)", fontWeight: 600 }}>납득되는 답변</dt>
            <dd style={{ margin: 0, background: "var(--mark-soft)", borderRadius: 8, padding: ".5rem .7rem" }}>{note.strong}</dd>
            <dt style={{ color: "var(--muted)", fontWeight: 600 }}><label htmlFor={`memo-${note.id}`}>나의 메모</label></dt>
            <dd style={{ margin: 0 }}>
              <textarea
                id={`memo-${note.id}`}
                rows={2}
                maxLength={500}
                value={memo}
                onChange={(e) => setMemo(e.target.value)}
                onBlur={() => { if (memo !== note.memo) { updateNote(note.id, { memo }); change(); } }}
                placeholder="다음에 답할 때 기억할 것을 적어 두세요. 이 브라우저에만 저장돼요."
                style={{ font: "inherit", width: "100%", border: "1px dashed var(--line-strong)", borderRadius: 8, padding: ".5rem .7rem", background: "var(--paper)", resize: "vertical" }}
              />
            </dd>
          </dl>
          <div style={{ display: "flex", gap: ".5rem", justifyContent: "flex-end", flexWrap: "wrap", marginTop: ".8rem" }}>
            <button type="button" className="link" style={{ ...muted, marginRight: "auto" }} onClick={() => { removeNote(note.id); change(); }}>
              오답노트에서 빼기
            </button>
            <button type="button" style={small} onClick={() => go(note.path)}>코드 보기</button>
            <button type="button" style={small} onClick={() => { updateNote(note.id, { solved: !note.solved }); change(); }}>
              {note.solved ? "다시 아직으로" : "해결함으로 표시"}
            </button>
            {canPractice && (
              <button type="button" className="primary" onClick={() => practiceNotes([note.id])}>이 질문 다시 풀기</button>
            )}
          </div>
        </>
      )}
    </li>
  );
}

/** 위쪽 메뉴 "오답노트" 화면 (면접관 모드 옆) */
export function Notebook({ go, canPractice }: { go: (path: string[]) => void; canPractice: boolean }) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [solved, setSolved] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const reload = () => {
    const list = readNotes();
    setNotes(list);
  };
  // 오답노트는 브라우저에만 있어서 화면이 뜬 뒤에 읽는다
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(reload, []);

  const todo = notes.filter((n) => !n.solved);
  const shown = notes.filter((n) => n.solved === solved);
  const first = shown[0]?.id ?? null;
  const opened = open ?? first;

  return (
    <article className="summary">
      <div style={{ display: "flex", alignItems: "center", gap: ".8rem", flexWrap: "wrap" }}>
        <h1 style={{ margin: 0 }}>오답노트</h1>
        <span style={muted}>면접에서 놓친 질문을 모았어요. 이 브라우저에만 저장돼요.</span>
        <span style={{ flex: 1 }} />
        {canPractice && todo.length > 0 && (
          <button type="button" className="primary" onClick={() => practiceNotes(todo.map((n) => n.id))}>
            이 질문들만 다시 연습 →
          </button>
        )}
      </div>
      <div style={{ display: "flex", gap: ".4rem", marginTop: ".8rem" }} role="group" aria-label="오답노트 거르기">
        <button type="button" aria-pressed={!solved} style={chip(!solved)} onClick={() => { setSolved(false); setOpen(null); }}>아직 {todo.length}</button>
        <button type="button" aria-pressed={solved} style={chip(solved)} onClick={() => { setSolved(true); setOpen(null); }}>해결함 {notes.length - todo.length}</button>
      </div>

      {shown.length === 0 ? (
        <div style={{ ...card, textAlign: "center", padding: "2rem 1rem" }}>
          <p style={{ fontWeight: 700 }}>{solved ? "아직 해결한 질문이 없어요." : notes.length ? "남은 질문이 없어요. 모두 해결했어요!" : "아직 담긴 질문이 없어요."}</p>
          <p style={{ ...muted, marginTop: ".3rem" }}>면접관 모드에서 면접을 보면 핵심을 놓친 질문이 여기에 저절로 모여요. 다시 풀어서 핵심을 다 짚으면 해결함으로 옮겨져요.</p>
          {canPractice && !solved && (
            <button type="button" className="primary" style={{ marginTop: ".9rem" }} onClick={() => { window.location.hash = "#/interview"; }}>면접관 모드로 가기 →</button>
          )}
        </div>
      ) : (
        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {shown.map((n) => (
            <Card key={n.id} note={n} open={opened === n.id} toggle={() => setOpen(opened === n.id ? "" : n.id)} go={go} canPractice={canPractice} change={reload} />
          ))}
        </ul>
      )}
    </article>
  );
}
