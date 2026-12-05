# 프론트엔드 규칙

- 화면은 `app/`, 컴포넌트는 `components/`, 타입과 데이터와 호출 함수는 `lib/`에 둔다.
- `backend/`를 import하지 않는다. 백엔드와는 HTTP(`lib/api.ts`)로만 만난다.
- 분석 결과 형식은 `lib/types.ts`의 `MapNode`가 기준이다. 바꾸기 전에 AI·백엔드 담당에게 알린다.
- 끝내기 전에 `npm run build`를 통과시킨다.
