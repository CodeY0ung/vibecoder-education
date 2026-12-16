// 오답노트: 면접에서 놓친 질문을 모아 두고 다시 연습한다. 윤성혜 담당
// 이 브라우저(localStorage)에만 저장하고 서버로 보내지 않는다. 프로젝트마다 따로 둔다.
import { project } from "@/lib/mock/data";
import type { Item } from "@/lib/mock/interview";
import type { Result } from "./Judged";
import type { MapNode } from "@/lib/types";

export type Note = {
  id: string;
  question: string;
  level?: 1 | 2 | 3;
  path: string[];
  where: string;
  /** 마지막으로 한 내 답변 (꼬리 질문 답 포함) */
  said: string;
  missing: { label: string; why: string }[];
  strong: string;
  memo: string;
  /** 핵심을 놓친 횟수 */
  misses: number;
  /** 마지막으로 푼 날 (ISO) */
  last: string;
  solved: boolean;
};

const PREFIX = "vibeon-notebook:";
const keyOf = () => PREFIX + project.id + project.name;
/** PDF 내보내기·불러오기(summary/projectPdf.ts)도 이 키를 쓴다 */
export const notebookKey = (map: MapNode) => PREFIX + map.id + map.name;

export function readNotes(): Note[] {
  try {
    const list = JSON.parse(localStorage.getItem(keyOf()) ?? "[]");
    return Array.isArray(list) ? (list as Note[]) : [];
  } catch {
    return [];
  }
}

function write(list: Note[]) {
  try {
    localStorage.setItem(keyOf(), JSON.stringify(list));
  } catch {
    /* 저장이 막힌 브라우저에서는 담지 않는다 */
  }
}

function made(item: Item, result: Result, old?: Note): Note {
  const missing = item.points.filter((_, i) => !result.hit[i]).map((p) => ({ label: p.label, why: p.why }));
  return {
    id: item.q.id,
    question: item.q.q,
    level: item.q.level,
    path: item.path,
    where: item.where,
    said: result.said,
    missing,
    strong: item.q.strong,
    memo: old?.memo ?? "",
    misses: (old?.misses ?? 0) + (missing.length ? 1 : 0),
    last: new Date().toISOString(),
    solved: missing.length === 0,
  };
}

/**
 * 면접을 마칠 때 부른다. 핵심을 놓친 질문은 담고(이미 있으면 갱신),
 * 오답노트에 있던 질문을 이번에 다 짚었으면 해결함으로 옮긴다. 담긴 질문 id를 돌려준다.
 */
export function recordInterview(asked: Item[], results: Result[]): string[] {
  const list = readNotes();
  asked.forEach((item, i) => {
    const r = results[i];
    if (!r) return;
    const at = list.findIndex((n) => n.id === item.q.id);
    const missed = r.hit.some((h) => !h);
    if (at >= 0) list[at] = made(item, r, list[at]);
    else if (missed) list.unshift(made(item, r));
  });
  write(list);
  return asked.filter((x) => list.some((n) => n.id === x.q.id)).map((x) => x.q.id);
}

/** 결과 화면의 "오답노트에 담기" 체크 */
export function keepNote(item: Item, result: Result, keep: boolean) {
  const list = readNotes().filter((n) => n.id !== item.q.id);
  if (keep) list.unshift({ ...made(item, result), solved: false });
  write(list);
}

export function updateNote(id: string, change: Partial<Note>) {
  write(readNotes().map((n) => (n.id === id ? { ...n, ...change } : n)));
}

export function removeNote(id: string) {
  write(readNotes().filter((n) => n.id !== id));
}

// 면접관 모드로 넘길 부탁. 면접관 모드가 열릴 때 한 번 꺼내 쓴다
let practice: string[] | null = null;

/** 오답노트 질문만 면접관 모드로 연습한다 */
export function practiceNotes(ids: string[]) {
  practice = ids;
  window.location.hash = "#/interview";
}

export function takePractice(): string[] | null {
  const ids = practice;
  practice = null;
  return ids;
}

/** 위쪽 메뉴의 오답노트 화면을 연다 */
export function showNotes() {
  window.location.hash = "#/notes";
}
