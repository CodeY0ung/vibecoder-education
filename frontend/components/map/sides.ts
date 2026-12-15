import type { MapNode, Side } from "@/lib/types";

export const SIDE_NAMES: Record<Side, string> = { client: "화면", server: "서버", store: "저장소" };

/** 단계의 칸. 서버가 정한 값을 쓰고, 예전 결과처럼 값이 없으면 파일 경로로 짐작한다. */
export function sideOf(step: MapNode): Side {
  if (step.io?.side) return step.io.side;
  const path = step.code?.path.toLowerCase() ?? "";
  return /\.(tsx|jsx|vue|svelte)$|(^|\/)(frontend|client|web)\//.test(path) ? "client" : "server";
}
