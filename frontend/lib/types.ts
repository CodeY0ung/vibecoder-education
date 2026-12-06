/** 설명의 근거가 되는 저장소의 파일과 줄 */
export type Evidence = { path: string; startLine: number; endLine: number };

export type Question = {
  id: string;
  q: string;
  /** 흔히 나오는 얕은 답변 */
  weak: string;
  /** 현업자가 납득하는 답변 */
  strong: string;
  followUp?: string;
  evidence?: Evidence[];
  /** 근거 없이 추정한 내용 */
  inferred?: boolean;
};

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

export type Edge = { from: string; to: string; label: string };

export type MapNode = {
  id: string;
  name: string;
  tech: string;
  summary: string;
  /** 면접에서 그대로 말할 수 있는 설명 */
  pitch: string;
  why?: { choice: string; alternative: string; limit: string };
  /** 부모 지도 위의 위치 (0~100), 없으면 자동 배치 */
  pos?: { x: number; y: number };
  children?: MapNode[];
  edges?: Edge[];
  code?: CodeBlock;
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
