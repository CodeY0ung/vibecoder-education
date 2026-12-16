// PDF 내보내기와 불러오기. 윤성혜 담당. 형식은 docs/specs/api-interview.md의 "PDF 내보내기와 불러오기"
// 서버를 부르지 않는다. 본문은 사람이 읽는 글이고, 바이브온에서 다시 열 때는 첨부한 project.json만 쓴다.
import { Unzlib } from "fflate";
import { PDFArray, PDFDict, PDFDocument, PDFName, PDFRawStream, PDFHexString, PDFString, rgb, type PDFFont, type PDFPage } from "pdf-lib";
import { allNodes } from "@/lib/mock/data";
import { parseMap, type Result, type SavedMeta } from "@/lib/loadResult";
import { knownKey } from "@/lib/savedProjects";
import type { Comparison, InterviewItem, MadePoint, MapNode } from "@/lib/types";
import { allItems, pointsKey } from "../interview/rubric";
import { notebookKey, type Note as NotebookNote } from "../interview/notebook";
import { LEVEL_NAMES } from "../interview/levels";
import { compareKey } from "./Alternatives";
import { isSentence, methodName } from "./why";
import { exampleIntro, introNotesKey } from "./Intro";

export const ATTACHMENT = "project.json";
export const PDF_LIMIT = 20 * 1024 * 1024;
// 첨부를 풀었을 때의 한도. 작은 PDF 안에 아주 크게 풀리는 첨부를 넣는 공격을 막는다
const JSON_LIMIT = 40 * 1024 * 1024;

/** 이 브라우저에만 있던 AI 결과와 내 글. 다시 열 때 API를 부르지 않게 함께 담는다 */
export type SavedExtras = {
  notes?: { role: string; story: string };
  /** 기능 id → [선택 이유] 다른 방법 비교 */
  compare?: Record<string, Comparison[]>;
  /** 질문 id → 만든 채점 기준 */
  points?: Record<string, MadePoint[]>;
  notebook?: NotebookNote[];
};

export type ProjectArchive = {
  version: 1;
  analysis: { id?: string; createdAt?: string; source?: unknown; map: MapNode; interview: InterviewItem[] };
  known: string[];
  saved?: SavedExtras;
};

export type Include = { intro: boolean; ready: boolean; notebook: boolean };

const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const isStr = (v: unknown): v is string => typeof v === "string";

function readJson(key: string): unknown {
  try {
    return JSON.parse(localStorage.getItem(key) ?? "null");
  } catch {
    return null;
  }
}

const validNotes = (v: unknown) => isObject(v) && isStr(v.role) && isStr(v.story) ? { role: v.role, story: v.story } : undefined;
const validCompare = (v: unknown): v is Comparison[] =>
  Array.isArray(v) && v.length > 0 && v.every((c) => isObject(c) && isStr(c.alternative) && isStr(c.whyMine) && isStr(c.whenBetter));
const validPoints = (v: unknown): v is MadePoint[] =>
  Array.isArray(v) && v.length > 0 &&
  v.every((p) => isObject(p) && isStr(p.label) && isStr(p.why) && isStr(p.follow) && Array.isArray(p.keywords) && p.keywords.every(isStr));
const validNote = (v: unknown): v is NotebookNote =>
  isObject(v) && isStr(v.id) && isStr(v.question) && Array.isArray(v.path) && v.path.every(isStr) && isStr(v.where) &&
  isStr(v.said) && isStr(v.strong) && isStr(v.memo) && isStr(v.last) && typeof v.misses === "number" && typeof v.solved === "boolean" &&
  Array.isArray(v.missing) && v.missing.every((m) => isObject(m) && isStr(m.label) && isStr(m.why)) &&
  (v.level === undefined || v.level === 1 || v.level === 2 || v.level === 3);

/** 지금 이 브라우저에 저장된 것 중 이 프로젝트의 것만 모은다 */
function collect(map: MapNode, include: Include): SavedExtras {
  const out: SavedExtras = {};
  if (include.intro) {
    const notes = validNotes(readJson(introNotesKey(map)));
    if (notes) out.notes = notes;
    const compare: Record<string, Comparison[]> = {};
    for (const { node } of allNodes(map)) {
      const v = node.why ? readJson(compareKey(node)) : null;
      if (validCompare(v)) compare[node.id] = v;
    }
    if (Object.keys(compare).length) out.compare = compare;
  }
  if (include.ready) {
    const v = readJson(pointsKey(map));
    if (isObject(v)) {
      const points = Object.fromEntries(Object.entries(v).filter(([, p]) => validPoints(p))) as Record<string, MadePoint[]>;
      if (Object.keys(points).length) out.points = points;
    }
  }
  if (include.notebook) {
    const v = readJson(notebookKey(map));
    if (Array.isArray(v) && v.some(validNote)) out.notebook = v.filter(validNote);
  }
  return out;
}

// ---- 본문 쓰기 ----

const PAGE = { width: 595.28, height: 841.89 }; // A4
const MARGIN = 54;
const INK = rgb(0.07, 0.09, 0.13);
const MUTED = rgb(0.42, 0.45, 0.5);
const GOOD = rgb(0.09, 0.5, 0.27);

// 글꼴에 없는 제어 문자는 빼고, 탭은 칸으로 바꾼다
const clean = (s: string) => s.replace(/\t/g, "  ").replace(/[\u0000-\u0008\u000b-\u001f\u007f​-‏﻿]/g, "");

class Writer {
  page!: PDFPage;
  y = 0;
  pages: PDFPage[] = [];
  constructor(private doc: PDFDocument, private regular: PDFFont, private bold: PDFFont) {
    this.newPage();
  }
  private newPage() {
    this.page = this.doc.addPage([PAGE.width, PAGE.height]);
    this.pages.push(this.page);
    this.y = PAGE.height - MARGIN;
  }
  /** 칸 너비에 맞춰 줄을 나눈다. 띄어쓰기에서 먼저 나누고, 한 낱말이 너무 길면 글자 단위로 나눈다 */
  private wrap(text: string, font: PDFFont, size: number, width: number): string[] {
    const lines: string[] = [];
    for (const para of clean(text).split(/\r?\n/)) {
      let line = "";
      for (const word of para.split(/(?<= )/)) {
        const next = line + word;
        if (font.widthOfTextAtSize(next.trimEnd(), size) <= width) {
          line = next;
          continue;
        }
        if (line) lines.push(line.trimEnd());
        line = "";
        for (const ch of word) {
          if (font.widthOfTextAtSize((line + ch).trimEnd(), size) > width && line) {
            lines.push(line.trimEnd());
            line = "";
          }
          line += ch;
        }
      }
      lines.push(line.trimEnd());
    }
    return lines;
  }
  gap(h: number) {
    this.y -= h;
  }
  text(text: string, o: { size?: number; bold?: boolean; color?: ReturnType<typeof rgb>; indent?: number; keep?: number } = {}) {
    const size = o.size ?? 10.5;
    const font = o.bold ? this.bold : this.regular;
    const indent = o.indent ?? 0;
    const lead = size * 1.55;
    const lines = this.wrap(text, font, size, PAGE.width - MARGIN * 2 - indent);
    // 제목은 다음 글과 떨어지지 않게 keep만큼 자리가 없으면 다음 쪽으로 넘긴다
    if (this.y - lead * lines.length - (o.keep ?? 0) < MARGIN) this.newPage();
    for (const line of lines) {
      if (this.y - lead < MARGIN) this.newPage();
      this.y -= lead;
      if (line) this.page.drawText(line, { x: MARGIN + indent, y: this.y + size * 0.3, size, font, color: o.color ?? INK });
    }
  }
  heading(text: string) {
    this.gap(14);
    this.text(text, { size: 14, bold: true, keep: 40 });
    this.gap(4);
  }
  rule() {
    this.gap(10);
    if (this.y < MARGIN + 20) this.newPage();
    this.page.drawLine({ start: { x: MARGIN, y: this.y }, end: { x: PAGE.width - MARGIN, y: this.y }, thickness: 0.6, color: MUTED, dashArray: [3, 3] });
    this.gap(4);
  }
  footers(name: string) {
    this.pages.forEach((p, i) => {
      const label = `${name} · ${i + 1} / ${this.pages.length}`;
      p.drawText(clean(label), { x: MARGIN, y: MARGIN / 2, size: 8, font: this.regular, color: MUTED });
    });
  }
}

async function fonts(): Promise<[ArrayBuffer, ArrayBuffer]> {
  const get = async (name: string) => {
    const res = await fetch(`/fonts/${name}`);
    if (!res.ok) throw new Error("PDF용 글꼴을 받지 못했어요. 인터넷 연결을 확인하고 다시 눌러 주세요.");
    return res.arrayBuffer();
  };
  return Promise.all([get("VibeOnPdfSans-Regular.ttf"), get("VibeOnPdfSans-Bold.ttf")]);
}

const day = (iso?: string) => {
  const d = iso ? new Date(iso) : new Date();
  return isNaN(d.getTime()) ? "" : d.toLocaleDateString("ko-KR", { year: "numeric", month: "2-digit", day: "2-digit" }).replace(/\.\s?/g, "-").replace(/-$/, "");
};

/** 지금 열린 프로젝트(lib/mock/data의 project)를 PDF로 만든다 */
export async function exportPdf(p: {
  map: MapNode; interview: InterviewItem[] | null; known: Set<string>; meta: SavedMeta | null; include: Include;
}): Promise<{ bytes: Uint8Array; name: string }> {
  const { map, meta, include } = p;
  const saved = collect(map, include);
  const questions = allNodes(map).flatMap(({ node }) => node.questions.map((q) => ({ q, where: node.name })));
  const known = include.ready ? questions.map(({ q }) => q.id).filter((id) => p.known.has(id)) : [];
  const archive: ProjectArchive = {
    version: 1,
    analysis: {
      ...(meta ? {
        id: meta.id, createdAt: meta.createdAt,
        source: { type: meta.type, name: meta.name, url: meta.url ?? null, private: meta.private, commit: meta.commit ?? null },
      } : {}),
      map, interview: p.interview ?? [],
    },
    known,
    ...(Object.keys(saved).length ? { saved } : {}),
  };

  const doc = await PDFDocument.create();
  const fontkit = (await import("@pdf-lib/fontkit")).default;
  doc.registerFontkit(fontkit);
  const [r, b] = await fonts();
  // 일부만 담기(subset)는 이 글꼴에서 글자가 빠져서 글꼴 전체를 넣는다
  const regular = await doc.embedFont(r, { subset: false });
  const bold = await doc.embedFont(b, { subset: false });
  const w = new Writer(doc, regular, bold);
  const name = meta?.name ?? map.name;
  doc.setTitle(`${name} 바이브온 분석`);
  doc.setCreator("바이브온");
  doc.setProducer("바이브온");

  w.text(name, { size: 22, bold: true });
  w.text(`바이브온 분석 · ${day(meta?.createdAt)}${include.ready ? ` · 준비됨 ${known.length}/${questions.length}` : ""}`, { color: MUTED });

  w.heading("1분 소개");
  const notes = saved.notes;
  const intro = exampleIntro(
    map,
    notes?.role.trim() ? { text: notes.role.trim(), source: "내가 적은 역할" } : undefined,
    notes?.story.trim() ? { text: notes.story.trim(), source: "내가 적은 문제·해결" } : undefined,
  );
  w.text(intro.oneMinute.map((l) => l.text).join(" "));
  if (notes?.story.trim()) {
    w.gap(6);
    w.text("어려웠던 문제와 해결 과정", { bold: true });
    w.text(notes.story.trim());
  }

  w.heading("구조");
  if (map.summary) w.text(map.summary);
  for (const area of map.children ?? []) {
    w.gap(4);
    w.text(`• ${area.name}${area.tech ? ` (${area.tech})` : ""}`, { bold: true });
    w.text(area.summary, { indent: 12 });
    for (const f of area.children ?? []) w.text(`– ${f.name}: ${f.summary}`, { indent: 12, color: MUTED });
  }

  const chosen = allNodes(map).filter(({ node }) => node.why);
  if (chosen.length) {
    w.heading("선택·대안·한계");
    for (const { node } of chosen) {
      const why = node.why!;
      w.gap(4);
      w.text(node.name, { bold: true });
      if (methodName(why)) w.text(`고른 방법: ${methodName(why)}`, { indent: 12 });
      if (isSentence(why.choice)) w.text(`고른 이유: ${why.choice}`, { indent: 12 });
      w.text(`다른 방법: ${why.alternative}`, { indent: 12 });
      w.text(`한계: ${why.limit}`, { indent: 12 });
      for (const c of saved.compare?.[node.id] ?? []) {
        w.text(`${c.alternative}와 비교: ${c.whyMine} 이 방법이 나을 때: ${c.whenBetter}`, { indent: 24, color: MUTED });
      }
    }
  }

  w.heading(`면접 질문 ${questions.length}개`);
  const points = new Map(include.ready ? allItems(p.interview).map((x) => [x.q.id, x.points]) : []);
  questions.forEach(({ q, where }, i) => {
    w.gap(6);
    const level = q.level ? `[${LEVEL_NAMES[q.level]}] ` : "";
    w.text(`${i + 1}. ${level}${q.q}`, { bold: true, keep: 30 });
    const meta = [where, include.ready && p.known.has(q.id) ? "✓ 준비됨" : ""].filter(Boolean).join(" · ");
    w.text(meta, { indent: 12, size: 9, color: include.ready && p.known.has(q.id) ? GOOD : MUTED });
    w.text(`좋은 답: ${q.strong}`, { indent: 12 });
    w.text(`얕은 답: ${q.weak}`, { indent: 12, color: MUTED });
    const must = points.get(q.id) ?? [];
    if (must.length) w.text(`꼭 짚을 것: ${must.map((x) => x.label).join(" / ")}`, { indent: 12 });
    if (q.followUp) w.text(`이어질 질문: ${q.followUp}`, { indent: 12, color: MUTED });
  });

  if (saved.notebook?.length) {
    w.heading("오답노트");
    for (const n of saved.notebook) {
      w.gap(6);
      w.text(`${n.question}${n.solved ? " (해결함)" : ""}`, { bold: true, keep: 30 });
      if (n.said) w.text(`내 답변: ${n.said}`, { indent: 12 });
      if (n.missing.length) w.text(`놓친 것: ${n.missing.map((m) => m.label).join(" / ")}`, { indent: 12, color: MUTED });
      if (n.memo) w.text(`메모: ${n.memo}`, { indent: 12 });
    }
  }

  w.rule();
  w.text(`첨부: ${ATTACHMENT} (바이브온 시작 화면의 [저장한 PDF 불러오기]로 다시 열 때 씁니다. 분석을 다시 하지 않아요.)`, { size: 9, color: MUTED });
  w.footers(`${name} · 바이브온`);

  await doc.attach(new TextEncoder().encode(JSON.stringify(archive)), ATTACHMENT, {
    mimeType: "application/json", description: "바이브온 프로젝트 파일", creationDate: new Date(), modificationDate: new Date(),
  });
  const safe = name.replace(/[\\/:*?"<>|\u0000-\u001f]/g, "_").slice(0, 60) || "project";
  return { bytes: await doc.save(), name: `${safe}-vibeon.pdf` };
}

// ---- 불러오기 ----

const NOT_OURS = "바이브온에서 저장한 PDF가 아니에요.";

/** 첨부 이름 목록(Names 트리)에서 project.json의 내용 스트림을 찾는다. 가지는 몇 단계까지만 따라간다 */
function findAttachment(tree: PDFDict | undefined, depth = 0): PDFRawStream | null {
  if (!tree || depth > 4) return null;
  const names = tree.lookupMaybe(PDFName.of("Names"), PDFArray);
  for (let i = 0; names && i + 1 < names.size(); i += 2) {
    const key = names.lookup(i);
    const label = key instanceof PDFString || key instanceof PDFHexString ? key.decodeText() : "";
    if (label !== ATTACHMENT) continue;
    const spec = names.lookup(i + 1);
    if (!(spec instanceof PDFDict)) return null;
    const stream = spec.lookupMaybe(PDFName.of("EF"), PDFDict)?.lookup(PDFName.of("F"));
    return stream instanceof PDFRawStream ? stream : null;
  }
  const kids = tree.lookupMaybe(PDFName.of("Kids"), PDFArray);
  for (let i = 0; kids && i < kids.size(); i++) {
    const kid = kids.lookup(i);
    const found = kid instanceof PDFDict ? findAttachment(kid, depth + 1) : null;
    if (found) return found;
  }
  return null;
}

/** 압축된 첨부를 한도 안에서만 푼다 */
function inflate(stream: PDFRawStream): Uint8Array {
  const filter = stream.dict.lookup(PDFName.of("Filter"));
  const raw = stream.getContents();
  if (filter === undefined) return raw;
  const name = filter instanceof PDFArray && filter.size() === 1 ? filter.lookup(0) : filter;
  if (!(name instanceof PDFName) || name.asString() !== "/FlateDecode") throw new Error(NOT_OURS);
  const parts: Uint8Array[] = [];
  let size = 0;
  const z = new Unzlib((chunk) => {
    size += chunk.length;
    if (size > JSON_LIMIT) throw new Error("PDF 안의 프로젝트 파일이 너무 커요.");
    parts.push(chunk);
  });
  z.push(raw, true);
  const out = new Uint8Array(size);
  let at = 0;
  for (const p of parts) {
    out.set(p, at);
    at += p.length;
  }
  return out;
}

function restore(map: MapNode, saved: unknown) {
  if (!isObject(saved)) return;
  const put = (key: string, value: unknown) => {
    // 이 브라우저에 이미 있는 내 글과 결과는 덮지 않는다
    if (localStorage.getItem(key) !== null) return;
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* 저장 공간이 모자라면 지도만 연다 */
    }
  };
  const notes = validNotes(saved.notes);
  if (notes) put(introNotesKey(map), notes);
  if (isObject(saved.compare)) {
    for (const { node } of allNodes(map)) {
      const v = saved.compare[node.id];
      if (node.why && validCompare(v)) put(compareKey(node), v);
    }
  }
  if (isObject(saved.points)) {
    const ids = new Set(allNodes(map).flatMap(({ node }) => node.questions.map((q) => q.id)));
    const points = Object.fromEntries(Object.entries(saved.points).filter(([id, p]) => ids.has(id) && validPoints(p)));
    if (Object.keys(points).length) put(pointsKey(map), points);
  }
  if (Array.isArray(saved.notebook) && saved.notebook.some(validNote)) put(notebookKey(map), saved.notebook.filter(validNote));
}

/** 바이브온에서 만든 PDF에서 프로젝트를 꺼낸다. PDF는 믿을 수 없는 입력이라 형식을 모두 다시 확인한다 */
export async function readPdf(file: File): Promise<Result> {
  if (file.size > PDF_LIMIT) throw new Error("PDF는 20MB까지 열 수 있어요.");
  let doc: PDFDocument;
  try {
    doc = await PDFDocument.load(await file.arrayBuffer(), { updateMetadata: false, throwOnInvalidObject: false });
  } catch {
    throw new Error("PDF를 읽지 못했어요. 파일이 깨지지 않았는지 확인해 주세요.");
  }
  const files = doc.catalog.lookupMaybe(PDFName.of("Names"), PDFDict)?.lookupMaybe(PDFName.of("EmbeddedFiles"), PDFDict);
  const stream = findAttachment(files);
  if (!stream) throw new Error(NOT_OURS);
  let data: unknown;
  try {
    data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(inflate(stream)));
  } catch (e) {
    throw e instanceof Error && e.message.includes("너무 커요") ? e : new Error(NOT_OURS);
  }
  if (!isObject(data) || !("version" in data)) throw new Error(NOT_OURS);
  if (data.version !== 1) throw new Error("이 바이브온이 아직 모르는 형식의 PDF예요. 화면을 새로 고친 뒤 다시 열어 주세요.");
  const result = parseMap(data.analysis);
  // 준비됨 표시는 지도에 있는 질문만 살린다
  const ids = new Set(allNodes(result.map).flatMap(({ node }) => node.questions.map((q) => q.id)));
  const known = Array.isArray(data.known) ? data.known.filter((id): id is string => isStr(id) && ids.has(id)) : [];
  if (result.meta) {
    const key = knownKey(result.meta.id);
    const before = readJson(key);
    const merged = new Set([...(Array.isArray(before) ? before.filter(isStr) : []), ...known]);
    try {
      localStorage.setItem(key, JSON.stringify([...merged]));
    } catch {
      /* 저장 공간이 모자라면 준비 표시 없이 연다 */
    }
  }
  restore(result.map, data.saved);
  return result;
}
