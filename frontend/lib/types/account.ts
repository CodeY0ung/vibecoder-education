// 로그인·계정의 형식. 정보남 담당. 기준은 docs/specs/api.md

export type Me = { id: string; name: string; provider: "github" | "google" | "kakao"; githubRepoAccess: boolean; admin: boolean };

/** 선택 동의. 기본은 둘 다 꺼짐 */
export type Consent = { keepText: boolean; training: boolean };
