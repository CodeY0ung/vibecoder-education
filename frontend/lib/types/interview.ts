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
  /** 난이도: 1 기본, 2 심화, 3 압박. 예시 프로젝트와 이전에 만든 결과에는 없다 */
  level?: 1 | 2 | 3;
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

export type Verdict = "used" | "mentioned" | "notUsed";

export type EvaluateResponse = {
  results: {
    verdict: Verdict;
    hit: boolean;
    quote: string | null;
    reason: string;
    evidence: Evidence[];
  }[];
  followUp: string | null;
};

/** 면접 준비의 1분·3분 소개를 만들 때 보내는 설명. 코드는 보내지 않는다. 형식은 docs/specs/api-interview.md */
type IntroPart = {
  name: string;
  tech: string;
  summary: string;
  pitch?: string;
  why?: { choice: string; alternative: string; limit: string } | null;
};

export type IntroRequest = {
  project: IntroPart;
  features: IntroPart[];
  role: string;
  /** 어려웠던 문제와 해결 과정. 1000자까지 */
  story: string;
};

/** 소개의 문장 하나. 마우스를 올리면 왜 필요한지와 출처를 보여 준다 */
export type IntroLine = {
  text: string;
  /** 면접에서 이 문장이 왜 필요한지 */
  purpose: string;
  /** 화면에 보일 출처. 예: 프로젝트 전체, 기능 "모임 참여", 내가 적은 역할 */
  sources: string[];
  /** 출처가 모두 보낸 자료에 있고 하나 이상인지 */
  traced: boolean;
};

export type IntroResponse = {
  oneMinute: IntroLine[];
  /** 1분 소개로 시작한다 */
  threeMinute: IntroLine[];
  /** 근거가 없어 본인이 직접 채워야 하는 부분 */
  toConfirm: string[];
};

/** 면접 준비에서 적은 역할이나 문제와 해결 과정을 AI로 다듬을 때 보내는 글. 형식은 docs/specs/api-interview.md */
export type PolishRequest = { field: "role" | "story"; text: string };

export type PolishResponse = {
  /** 다듬은 글. 적지 않은 사실은 보태지 않는다 */
  text: string;
  /** 면접에서 물을 만한데 적지 않은 부분 */
  missing: string[];
};
