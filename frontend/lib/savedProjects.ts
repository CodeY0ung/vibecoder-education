import { parseMap, type Result, type SavedMeta } from "./loadResult";

// 분석 결과를 이 브라우저에만 남긴다. 서버에는 보관하지 않는다(FR-12, FR-23)
// shortcut: localStorage(브라우저마다 약 5MB), 결과가 커서 자주 넘치면 IndexedDB로 바꾼다
const LIST = "vibeon-projects";
const CURRENT = "vibeon-current";
const itemKey = (id: string) => `vibeon-project:${id}`;
export const knownKey = (id: string) => `vibe-known:${id}`;

function read<T>(key: string, fallback: T): T {
  try {
    return JSON.parse(localStorage.getItem(key) ?? "") as T;
  } catch {
    return fallback;
  }
}

export const listProjects = (): SavedMeta[] => read<SavedMeta[]>(LIST, []);

/** 저장 공간이 모자라면 false. 화면은 저장 없이 계속 연다 */
export function saveProject(result: Result, user: string | null = null): boolean {
  if (!result.meta) return false;
  const before = listProjects().find((p) => p.id === result.meta!.id);
  // 처음 저장할 때의 주인을 유지한다
  const owner = before ? before.owner : result.meta.private && user ? user : undefined;
  const meta: SavedMeta = { ...result.meta, owner };
  const analysis = {
    id: meta.id, createdAt: meta.createdAt,
    source: { type: meta.type, name: meta.name, url: meta.url ?? null, private: meta.private, commit: meta.commit ?? null },
    map: result.map, interview: result.interview,
  };
  const key = itemKey(meta.id);
  const existed = localStorage.getItem(key) !== null;
  try {
    // 저장한 결과를 다시 열 때는 목록 순서만 바꾼다
    if (!existed) localStorage.setItem(key, JSON.stringify(analysis));
    localStorage.setItem(LIST, JSON.stringify([meta, ...listProjects().filter((p) => p.id !== meta.id)]));
    return true;
  } catch {
    // 이번에 쓴 것만 되돌린다. 전에 저장해 둔 결과는 지우지 않는다
    if (!existed) localStorage.removeItem(key);
    return existed;
  }
}

/** 깨졌거나 없으면 null. 저장된 값도 화면에 넣기 전에 형식을 다시 확인한다 */
export function readProject(id: string): Result | null {
  try {
    return parseMap(JSON.parse(localStorage.getItem(itemKey(id)) ?? ""));
  } catch {
    return null;
  }
}

export function deleteProject(id: string): void {
  localStorage.removeItem(itemKey(id));
  localStorage.removeItem(knownKey(id));
  localStorage.setItem(LIST, JSON.stringify(listProjects().filter((p) => p.id !== id)));
  if (currentProject() === id) setCurrentProject(null);
}

/** 로그아웃·탈퇴: 공용 컴퓨터에 비공개 코드가 남지 않게 한다. keep을 주면 다른 사람(세션이 끝난 사람)이 저장한 것만 지운다 */
export function deletePrivateProjects(keep?: string | null): string[] {
  const gone = (p: SavedMeta) => (keep === undefined ? p.private : p.private && !!p.owner && p.owner !== keep);
  const ids = listProjects().filter(gone).map((p) => p.id);
  ids.forEach(deleteProject);
  return ids;
}

// 새로고침하면 보던 프로젝트를 다시 연다. 탭을 닫으면 잊는다
export const currentProject = () => sessionStorage.getItem(CURRENT);
export const setCurrentProject = (id: string | null) =>
  id ? sessionStorage.setItem(CURRENT, id) : sessionStorage.removeItem(CURRENT);
