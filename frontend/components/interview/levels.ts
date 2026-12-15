// 면접관 모드에서 질문을 고르는 순서와 단어 판정의 근거. 윤성혜 담당
import type { Item } from "@/lib/mock/interview";

export const LEVEL_NAMES = { 1: "기본", 2: "심화", 3: "압박" } as const;
const levelOf = (x: Item) => x.q.level ?? 2;

/** 질문 count개를 난이도가 섞이게 고르고, 쉬운 질문부터 묻는다. 난이도가 없으면 앞에서부터 고른다 */
export function pick(items: Item[], count: number): Item[] {
  const groups = ([1, 2, 3] as const).map((level) => items.filter((x) => levelOf(x) === level));
  const chosen: Item[] = [];
  for (let round = 0; chosen.length < count && round < items.length; round++)
    for (const group of groups) if (group[round] && chosen.length < count) chosen.push(group[round]);
  return chosen.sort((a, b) => levelOf(a) - levelOf(b));
}

/** 단어 판정: 핵심마다 답변에서 찾은 단어. 없으면 null. lib/mock/interview.ts의 judge와 같은 규칙이다 */
export function matched(item: Item, said: string): (string | null)[] {
  const t = said.toLowerCase().replace(/\s/g, "");
  return item.points.map((p) => t.match(p.match)?.[0] ?? null);
}
