import type { Erd, Flow } from "../types";

// 예시 프로젝트 "모여봐"의 prisma/schema.prisma에서 뽑은 ERD
export const erd: Erd = {
  tables: [
    {
      name: "Group",
      path: ["db", "schema"],
      fields: [
        { name: "id", type: "String", key: "PK" },
        { name: "title", type: "String" },
        { name: "capacity", type: "Int" },
        { name: "status", type: "Status" },
        { name: "ownerId", type: "String" },
        { name: "createdAt", type: "DateTime" },
      ],
    },
    {
      name: "Member",
      path: ["db", "schema"],
      fields: [
        { name: "userId", type: "String", key: "PK" },
        { name: "groupId", type: "String", key: "FK" },
      ],
    },
    {
      name: "User",
      path: ["auth", "oauth"],
      fields: [
        { name: "id", type: "String", key: "PK" },
        { name: "name", type: "String" },
        { name: "email", type: "String" },
      ],
    },
  ],
  relations: [
    { from: "Member", to: "Group", label: "groupId로 연결, 모임 하나에 여러 참여자" },
    { from: "Member", to: "User", label: "userId 이름으로 추정, @relation 선언 없음", guessed: true },
    { from: "Group", to: "User", label: "ownerId 이름으로 추정, @relation 선언 없음", guessed: true },
  ],
};

export const flows: Flow[] = [
  {
    name: "모임 참여",
    steps: [
      { kind: "action", title: "참여하기 버튼 클릭", detail: "버튼을 잠그고 요청을 보냅니다.", path: ["web", "join-button"] },
      { kind: "function", title: "POST /api/groups/[id]/join", detail: "세션에서 userId를 꺼내고 Serializable 트랜잭션을 엽니다.", path: ["api", "join"] },
      { kind: "data", title: "Member 행 추가", detail: "정원을 세어 남은 자리가 있을 때만 (userId, groupId)를 저장합니다.", path: ["db", "schema"] },
      { kind: "screen", title: "참여 완료 표시", detail: "응답을 받으면 버튼이 '참여함'으로 바뀝니다.", path: ["web", "join-button"] },
    ],
  },
  {
    name: "모임 목록 보기",
    steps: [
      { kind: "action", title: "첫 화면 접속", detail: "주소를 열면 서버 컴포넌트가 바로 실행됩니다.", path: ["web", "feed"] },
      { kind: "function", title: "prisma.group.findMany", detail: "모집 중인 모임을 최신순으로, 인원수(_count)와 함께 한 번에 가져옵니다.", path: ["web", "feed"] },
      { kind: "data", title: "Group, Member 조회", detail: "(status, createdAt) 인덱스로 정렬 없이 읽습니다.", path: ["db", "schema"] },
      { kind: "screen", title: "목록 HTML 응답", detail: "로딩 스피너 없이 완성된 목록이 보입니다.", path: ["web", "feed"] },
    ],
  },
];
