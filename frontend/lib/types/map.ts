// 지도(분석 결과)의 형식. 이우영 담당. 기준은 docs/specs/api.md
import type { Evidence } from "./common";
import type { Question } from "./interview";

export type CodeNote = {
  from: number;
  to: number;
  title: string;
  body: string;
};

export type CodeBlock = {
  path: string;
  startLine: number;
  source: string;
  notes: CodeNote[];
};

// guessed: 코드에서 직접 호출을 확인하지 못한 연결
export type Edge = { from: string; to: string; label: string; guessed?: boolean };

/** 첫 화면의 큰 구조. layer는 1 화면, 2 서버, 3 저장소와 외부 서비스 */
export type Architecture = {
  parts: { id: string; layer: number; name: string; tech: string; summary: string }[];
  links: { from: string; to: string; label: string }[];
};

/** 기능 화면의 칸: 화면(사용자 포함), 서버, 저장소와 외부 서비스 */
export type Side = "client" | "server" | "store";

export type MapNode = {
  id: string;
  name: string;
  tech: string;
  summary: string;
  /** 면접에서 그대로 말할 수 있는 설명 */
  pitch: string;
  /** name: 고른 방법의 짧은 이름(20자 이하). 이 칸이 생기기 전 결과에는 없다. choice: 이렇게 만들면 좋은 점 1~2문장 */
  why?: { name?: string; choice: string; alternative: string; limit: string };
  /** 부모 지도 위의 위치 (0~100), 없으면 자동 배치 */
  pos?: { x: number; y: number };
  children?: MapNode[];
  edges?: Edge[];
  code?: CodeBlock;
  /** 기능에서 데이터가 한 번 출발해 도착할 때까지의 묶음. steps는 하위 노드 id */
  segments?: { from: string; to: string; steps: string[]; failure?: boolean; fromSide?: Side; toSide?: Side }[];
  /** 단계가 받고 넘기는 데이터와, 실패·예외로 갈라지는 곳 */
  io?: { receives: string; passes: string; branches: string[]; side?: "client" | "server" };
  /** 하위 노드가 실행 순서인 기능 */
  flow?: boolean;
  /** 최상위 노드에만 있다 */
  architecture?: Architecture;
  questions: Question[];
  evidence?: Evidence[];
  inferred?: boolean;
};

export type ErdField = { name: string; type: string; key?: "PK" | "FK" };
export type ErdTable = { name: string; fields: ErdField[]; path?: string[] };
// guessed: 스키마에 관계가 선언되지 않아 이름으로 추정한 관계
export type ErdRelation = { from: string; to: string; label: string; guessed?: boolean };
export type Erd = { tables: ErdTable[]; relations: ErdRelation[] } | null;

export type FlowStep = { kind: "action" | "function" | "data" | "screen"; title: string; detail: string; path?: string[] };
export type Flow = { name: string; steps: FlowStep[] };
