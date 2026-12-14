// 관리자 화면의 형식. 이우영 담당. 기준은 docs/specs/api.md

/** GET /api/admin/summary. 숫자만 온다. 표본이 적은 항목은 "5건 미만 합계"로 합쳐져 온다 */
type Count<K extends string> = { [key in K]: string } & { count: number };
type LlmRow = { calls: number; failed: number; retries: number; inputTokens: number; outputTokens: number; cost: number; avgMs: number | null };
export type AdminOverview = {
  analyses: number; successRate: number | null; avgSeconds: number | null; cost: number; limits: number; queueMax: number;
};
export type AdminSummary = {
  days: number;
  minSamples: number;
  warnings: string[];
  overview: AdminOverview;
  previous: AdminOverview;
  costToday: number;
  costLimit: number;
  consents: { keepText: number; training: number; texts: number };
  daily: { day: string; analyses: number; logins: number; asks: number; evaluations: number; tours: number; cost: number }[];
  analysis: {
    total: number; done: number; failed: number; canceled: number;
    avgSeconds: number | null; p50Seconds: number | null; p95Seconds: number | null; avgWaitSeconds: number | null;
    github: number; zip: number; private: number;
    failedSteps: Count<"step">[]; failures: Count<"reason">[]; files: Count<"bucket">[]; sizes: Count<"bucket">[];
    avgFeatures: number | null; avgQuestions: number | null; provenShare: number | null;
  };
  repos: {
    languages: { lang: string; repos: number; share: number }[];
    tags: Count<"tag">[];
    unsupported: { ext: string; repos: number; files: number }[];
  };
  llm: LlmRow & { byLabel: (LlmRow & { label: string })[]; byEffort: (LlmRow & { effort: string })[]; statuses: Count<"status">[] };
  quality: { quoteMatch: number | null; provenShare: number | null; guessShare: number | null; refusals: Count<"status">[] };
  interview: {
    evaluations: number; failed: number; avgMs: number | null; hitRate: number | null;
    sessions: number; sessionHitRate: number | null; fallbackRate: number | null; dontKnowRate: number | null;
    followUps: number; followUpGain: number | null;
    items: { slot: number; answers: number; hitRate: number | null; level: "easy" | "hard" | "" }[];
  };
  ask: { total: number; avgMs: number | null; byStatus: Count<"status">[]; topics: { topic: string; count: number; noEvidence: number }[] };
  feedback: { target: string; up: number; down: number; reasons: Count<"reason">[] }[];
  journey: {
    tourStarts: number; tourFinished: number; tourExits: Count<"step">[];
    exampleOpens: number; logins: number; loginFailures: number; pdfExports: number; resultLoads: number;
    visits: number; returnRate: number | null;
  };
  operations: { limits: Count<"reason">[]; queueMax: number; errors: Count<"reason">[] };
};
export type AdminAudit = { at: string; actor: string; action: string };
export type AdminNote = { id: number; at: string; area: string; text: string; done: boolean; actor: string };
/** needsApproval: 등록된 관리자가 둘 이상이라, 올린 변경을 다른 관리자가 승인해야 반영된다 */
export type AdminSettings = {
  values: Record<string, string>; canEdit: boolean; needsApproval: boolean;
  pending: { name: string; value: string; actor: string }[];
};
