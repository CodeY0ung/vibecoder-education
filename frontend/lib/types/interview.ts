// 면접 질문, 면접 항목, 답변 판정의 형식. 윤성혜 담당. 기준은 docs/specs/api.md
import type { Evidence, Source } from "./common";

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

/** 면접관 모드에서 묻는 질문 하나. 형식은 docs/specs/api.md의 InterviewItem */
export type InterviewItem = {
  questionId: string;
  /** 그 질문이 있는 노드까지의 id (root 제외) */
  path: string[];
  points: { label: string; why: string; follow: string; keywords: string[] }[];
};

export type EvaluateRequest = {
  store?: boolean;
  question: string;
  points: { label: string; why: string }[];
  answer: string;
  sources: Source[];
};

export type EvaluateResponse = {
  results: {
    verdict: "used" | "mentioned" | "notUsed";
    hit: boolean;
    quote: string | null;
    reason: string;
    evidence: Evidence[];
  }[];
  followUp: string | null;
};
