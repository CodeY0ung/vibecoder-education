// 질문 도우미의 형식. 박소연 담당. 기준은 docs/specs/api.md
import type { Evidence, Source } from "./common";
import type { CodeNote } from "./map";

export type AskRequest = {
  /** 질문과 답변을 보관해도 된다고 사용자가 골랐는지 (선택 동의) */
  store?: boolean;
  question: string;
  path: string[];
  note: CodeNote | null;
  sources: Source[];
  allowGuess: boolean;
  candidates: { questionId: string; q: string }[];
};

export type AskResponse = {
  status: "matched" | "answered" | "guess" | "noEvidence";
  answer: {
    title: string;
    steps: { say: string; path: string[]; lines?: [number, number]; evidence?: Evidence[] }[];
    yourTurn?: string;
  } | null;
  matchedQuestionId: string | null;
};
