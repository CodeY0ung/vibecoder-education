// 여러 기능이 함께 쓰는 형식. 공통이라 바꾸기 전에 팀에 알린다. 기준은 docs/specs/api.md

/** 설명의 근거가 되는 저장소의 파일과 줄 */
export type Evidence = { path: string; startLine: number; endLine: number };

/** 서버가 코드를 보관하지 않아, 질문과 판정 요청에 관련 코드를 함께 보낸다 */
export type Source = { path: string; startLine: number; source: string };
