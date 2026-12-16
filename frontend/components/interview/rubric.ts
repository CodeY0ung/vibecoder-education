// 면접 질문의 채점 기준(꼭 짚을 핵심). 윤성혜 담당
// 질문 원본은 분석 결과의 지도 질문([면접 질문] 탭의 목록)이고, 면접관 모드도 이 목록 전체에서 고른다.
// 채점 기준은 예시 프로젝트 → 분석 결과의 interview → 이 브라우저에 저장한 것 순서로 찾고,
// 없으면 POST /api/interview/points로 처음 한 번만 만든다.
import { api } from "@/lib/api";
import { allNodes, isExample, project, trail } from "@/lib/mock/data";
import { items as exampleItems, realItems, type Item, type Point } from "@/lib/mock/interview";
import type { InterviewItem, MapNode, MadePoint, PointsRequest, PointsResponse, Question, Source } from "@/lib/types";

const POINTS_PREFIX = "vibeon-points:";
const ASKED_PREFIX = "vibeon-asked:";
const MAX_RECENT = 60;
const MAX_CODE_CHARS = 9000; // 서버 한도(12,000자) 안에서 질문과 답변 자리를 남긴다

const keyOf = (prefix: string) => prefix + project.id + project.name;
/** 만든 채점 기준을 저장하는 키. PDF 내보내기·불러오기(summary/projectPdf.ts)도 이 키를 쓴다 */
export const pointsKey = (map: MapNode) => POINTS_PREFIX + map.id + map.name;

function read<T>(prefix: string, empty: T): T {
  try {
    return (JSON.parse(localStorage.getItem(keyOf(prefix)) ?? "null") as T) ?? empty;
  } catch {
    return empty;
  }
}

function save(prefix: string, value: unknown) {
  try {
    localStorage.setItem(keyOf(prefix), JSON.stringify(value));
  } catch {
    // 저장 공간이 없으면 이번 화면에서만 쓴다
  }
}

const escape = (word: string) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** 서버가 만든 핵심을 화면의 핵심으로. 낱말이 없으면 단어 판정에서 아무것도 맞지 않는다 */
function toPoint(p: MadePoint): Point {
  const words = p.keywords.filter(Boolean).map(escape);
  return { label: p.label, why: p.why, follow: p.follow, match: new RegExp(words.length ? words.join("|") : "(?!)") };
}

function stored(): Record<string, MadePoint[]> {
  const value = read<Record<string, MadePoint[]>>(POINTS_PREFIX, {});
  return value && typeof value === "object" ? value : {};
}

/** 지도 질문 전체를 면접 항목으로. 채점 기준을 아직 못 찾은 질문은 points가 빈 배열이다 */
export function allItems(real: InterviewItem[] | null): Item[] {
  const known = new Map((isExample() || !real ? exampleItems : realItems(real)).map((x) => [x.q.id, x.points]));
  const cache = isExample() ? {} : stored();
  return allNodes().flatMap(({ node, path }) =>
    node.questions.map((q) => ({
      q, path, where: node.name,
      points: known.get(q.id) ?? (cache[q.id]?.length ? cache[q.id].map(toPoint) : []),
    })),
  );
}

/** [면접 질문] 탭에서 질문 하나의 채점 기준 */
export function itemOf(q: Question, real: InterviewItem[] | null): Item | undefined {
  return allItems(real).find((x) => x.q.id === q.id);
}

/** 그 질문이 있는 기능의 코드. 전체 질문은 코드를 보내지 않는다 */
export function codeFor(path: string[]): Source[] {
  const nodes: MapNode[] = path.length ? (trail(path).at(-1)?.children ?? []) : [];
  const out: Source[] = [];
  let size = 0;
  for (const { code } of nodes) {
    if (!code || size + code.source.length > MAX_CODE_CHARS) continue;
    size += code.source.length;
    out.push({ path: code.path, startLine: code.startLine, source: code.source });
  }
  return out;
}

/** 좋은 답을 말할 순서대로 문장마다 나눈다. 따옴표 안의 문장은 나누지 않는다 */
export function steps(text: string): string[] {
  const out: string[] = [];
  let quoted = 0;
  let current = "";
  const chars = [...text];
  chars.forEach((ch, i) => {
    if (ch === "“") quoted += 1;
    if (ch === "”") quoted = Math.max(0, quoted - 1);
    current += ch;
    if (quoted === 0 && /[.!?。]/.test(ch) && (chars[i + 1] ?? " ").trim() === "") {
      out.push(current.trim());
      current = "";
    }
  });
  if (current.trim()) out.push(current.trim());
  return out;
}

/** 핵심을 만들지 못했을 때: 납득되는 답변의 문장을 핵심으로 쓴다. 저장하지 않아 다음에 다시 만든다 */
function fallback(q: Question): Point[] {
  return steps(q.strong).slice(0, 3).map((line) => ({
    label: line, why: "", follow: q.followUp ?? "그 부분을 조금 더 자세히 설명해 주세요.", match: /(?!)/,
  }));
}

const making = new Map<string, Promise<{ points: Point[]; made: boolean }>>();

/** 채점 기준이 없는 질문의 핵심을 만들고 이 브라우저에 저장한다. 같은 질문을 동시에 두 번 부르지 않는다 */
export function makePoints(item: Item): Promise<{ points: Point[]; made: boolean }> {
  const id = item.q.id;
  const saved = stored()[id];
  if (saved?.length) return Promise.resolve({ points: saved.map(toPoint), made: true });
  const running = making.get(id);
  if (running) return running;
  const body: PointsRequest = {
    question: item.q.q, strong: item.q.strong, weak: item.q.weak, followUp: item.q.followUp ?? "", sources: codeFor(item.path),
  };
  const job = api<PointsResponse>("/api/interview/points", { method: "POST", body: JSON.stringify(body) })
    .then((reply) => {
      if (!Array.isArray(reply?.points) || reply.points.length === 0) throw new Error("빈 핵심");
      save(POINTS_PREFIX, { ...stored(), [id]: reply.points });
      return { points: reply.points.map(toPoint), made: true };
    })
    .catch(() => ({ points: fallback(item.q), made: false }))
    .finally(() => making.delete(id));
  making.set(id, job);
  return job;
}

/** 최근에 물은 질문 id. 오래된 것이 앞이다 */
export function recentAsked(): string[] {
  const list = read<string[]>(ASKED_PREFIX, []);
  return Array.isArray(list) ? list : [];
}

export function rememberAsked(ids: string[]) {
  const list = recentAsked().filter((id) => !ids.includes(id));
  save(ASKED_PREFIX, [...list, ...ids].slice(-MAX_RECENT));
}
