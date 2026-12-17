// 선택 이유(why) 칸을 문장으로 바꾼다. 윤성혜 담당
// 예시 프로젝트는 choice·alternative에 짧은 이름("Serializable 트랜잭션")이 있고,
// 실제 분석 결과(이우영 님 map_prompts.py)는 완성된 문장("…정확도를 높입니다.")이 온다. 둘 다 자연스럽게 읽히게 한다.
// 2026-12-16부터 분석 결과에 방법 이름(why.name)이 함께 온다. 그 전 결과에는 없다.
import type { MapNode } from "@/lib/types";

type Why = NonNullable<MapNode["why"]>;

export const end = (s: string) => (/[.!?。]$/.test(s.trim()) ? s.trim() : `${s.trim()}.`);

/** 마침표로 끝나거나 "~다", "~요"로 끝나면 문장으로 본다 */
export const isSentence = (s: string) => /([.!?。]|[다요])$/.test(s.trim());

/** 첫 문장만. 긴 소개(pitch)를 카드에 통째로 붙이지 않는다 */
export const firstSentence = (s: string) => s.trim().split(/(?<=[.!?。])\s+/)[0] ?? "";

/** 고른 방법의 짧은 이름. name이 없거나 문장처럼 길면, choice가 짧은 이름(예시 프로젝트)일 때 그것을 쓴다. 없으면 "" */
export function methodName(why: Why): string {
  const name = why.name?.trim() ?? "";
  if (name && name.length <= 30 && !/[.!?。]$/.test(name)) return name;
  return isSentence(why.choice) ? "" : why.choice.trim();
}

/** ① 왜 골랐나요 */
export function chosenLine(why: Why): string {
  const name = methodName(why);
  if (!isSentence(why.choice)) return `${why.choice.trim()} 방식을 썼습니다.`;
  return name ? `${name} 방식을 썼습니다. ${end(why.choice)}` : end(why.choice);
}

/** ② 다른 방법은요 */
export const otherLine = (alternative: string) =>
  isSentence(alternative) ? end(alternative) : end(`다른 방법으로는 ${alternative.trim()}도 있었습니다`);
