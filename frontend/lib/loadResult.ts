import type { MapNode } from "./types";

// 서버의 분석 결과와, 개발할 때 불러오는 결과 파일을 화면에 넣기 전에 형식을 확인한다.

const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object";
const hasStrings = (o: Record<string, unknown>, ...keys: string[]) => keys.every((k) => typeof o[k] === "string");

const isList = (v: unknown, ...keys: string[]) => Array.isArray(v) && v.every((x) => isObject(x) && hasStrings(x, ...keys));

function isNode(v: unknown, depth: number): v is MapNode {
  if (!isObject(v) || depth > 2 || !hasStrings(v, "id", "name", "tech", "summary", "pitch")) return false;
  if (!Array.isArray(v.questions) || !v.questions.every((q) => isObject(q) && hasStrings(q, "id", "q", "weak", "strong"))) return false;
  if (v.edges !== undefined && !(Array.isArray(v.edges) && v.edges.every((e) => isObject(e) && hasStrings(e, "from", "to", "label")))) return false;
  if (v.code !== undefined) {
    const c = v.code;
    if (!isObject(c) || !hasStrings(c, "path", "source") || typeof c.startLine !== "number") return false;
    // 코드 화면은 줄 해설이 하나 이상 있어야 한다
    if (!Array.isArray(c.notes) || !c.notes.length) return false;
    if (!c.notes.every((n) => isObject(n) && hasStrings(n, "title", "body") && typeof n.from === "number" && typeof n.to === "number")) return false;
  }
  const a = v.architecture;
  if (a !== undefined && !(isObject(a) && isList(a.parts, "id", "name", "tech", "summary") && isList(a.links, "from", "to", "label"))) return false;
  const legs = v.segments;
  if (legs !== undefined && !(isList(legs, "from", "to") && (legs as { steps?: unknown }[]).every((l) => Array.isArray(l.steps)))) return false;
  const io = v.io;
  if (io !== undefined && !(isObject(io) && hasStrings(io, "receives", "passes") && Array.isArray(io.branches))) return false;
  return v.children === undefined || (Array.isArray(v.children) && v.children.every((c) => isNode(c, depth + 1)));
}

/** 분석 결과(Analysis)에서 지도를 꺼낸다. 형식이 다르면 이유를 담아 던진다. */
export function parseMap(data: unknown): MapNode {
  if (!isObject(data) || !isNode(data.map, 0) || data.map.id !== "root") throw new Error("분석 결과 형식이 아니에요.");
  return data.map;
}

export function parseResult(text: string): MapNode {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw new Error("JSON 파일이 아니에요.");
  }
  return parseMap(data);
}
