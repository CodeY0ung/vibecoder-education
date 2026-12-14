# 프론트엔드 규칙

작업 목록은 `docs/specs/frontend.md`, 서버와 주고받는 형식은 `docs/specs/api.md`에 있다.

- 화면 흐름(UX)은 지금 프로토타입을 유지한다.
- 화면은 `app/`, 컴포넌트는 `components/`, 타입과 데이터와 호출 함수는 `lib/`에 둔다.
- `backend/`를 import하지 않는다. 백엔드와는 HTTP(`lib/api.ts`)로만 만난다.
- 형식은 `lib/types/`에 사람별로 있다: `map.ts`·`admin.ts` 이우영, `interview.ts` 윤성혜, `rag.ts` 박소연, `account.ts` 정보남, `common.ts` 공통. 다른 파일은 `@/lib/types`에서 가져온다.
- 분석 결과 형식은 `lib/types/map.ts`의 `MapNode`가 기준이다. 바꾸기 전에 모든 담당자에게 알린다.
- `components/Tour.tsx`는 화면의 class와 예시 노드 id에 의존한다. 바꾸면 튜토리얼을 확인한다.
- 끝내기 전에 `npm run build`를 통과시킨다.
