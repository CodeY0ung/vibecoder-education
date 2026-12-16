// 면접관 모드에서 질문을 고르는 순서와 단어 판정의 근거. 윤성혜 담당
import type { Item } from "@/lib/mock/interview";

export const LEVEL_NAMES = { 1: "기본", 2: "심화", 3: "압박" } as const;
const levelOf = (x: Item) => x.q.level ?? 2;

/** 같은 난이도 안의 순서: 섞은 뒤, 한 번도 안 나온 질문을 앞에, 최근에 나온 질문일수록 뒤에 둔다 */
function order(group: Item[], recent: string[], random: () => number): Item[] {
  const shuffled = group.map((x) => [x, random()] as const).sort((a, b) => a[1] - b[1]).map(([x]) => x);
  const rank = (x: Item) => recent.indexOf(x.q.id); // -1은 안 나온 질문, 클수록 최근
  return shuffled.map((x, i) => [x, i] as const).sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1]).map(([x]) => x);
}

/** 질문 count개를 난이도가 섞이게 고르고, 쉬운 질문부터 묻는다.
 *  같은 난이도 안에서는 섞고, 최근에 나온 질문(recent, 오래된 것이 앞)은 뒤로 미룬다 */
export function pick(items: Item[], count: number, recent: string[] = [], random: () => number = Math.random): Item[] {
  const groups = ([1, 2, 3] as const).map((level) => order(items.filter((x) => levelOf(x) === level), recent, random));
  const chosen: Item[] = [];
  for (let round = 0; chosen.length < count && round < items.length; round++)
    for (const group of groups) if (group[round] && chosen.length < count) chosen.push(group[round]);
  return chosen.sort((a, b) => levelOf(a) - levelOf(b));
}

/** 단어 판정: 핵심마다 답변에서 찾은 단어. 없으면 null. lib/mock/interview.ts의 judge와 같은 규칙이다 */
export function matched(item: Item, said: string): (string | null)[] {
  const t = said.toLowerCase().replace(/\s/g, "");
  // 빈 답("모르겠어요")은 어떤 패턴과도 맞지 않은 것으로 본다
  if (!t) return item.points.map(() => null);
  return item.points.map((p) => t.match(p.match)?.[0] ?? null);
}
