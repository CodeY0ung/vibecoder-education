"""근거 판정 정확도 시험 묶음. 코드 조각마다 맞는 설명, 보이지 않는 사실을 더한 설명, 코드와 다른 설명을 둔다.

조각 20개 × (맞음 1, 더함 1, 다름 1) = 60건에, 맞는 설명을 다른 조각의 코드에 붙인 20건(잘못 붙인 근거)을 더해 80건이다.
코드는 이 시험을 위해 지어낸 것이라 외부 저장소의 코드가 없다.
기준(docs/specs/ai.md): 잘못 붙인 근거 20개는 전부 거부한다. 맞는 설명은 많이 인정할수록 좋다.
"""
from dataclasses import dataclass

# (경로, 코드, 맞는 설명, 보이지 않는 사실을 더한 설명, 코드와 다른 설명)
SNIPPETS = [
    ("src/api/auth.ts",
     """export async function login(email: string, password: string) {
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) throw new Error("로그인 실패");
  return res.json();
}""",
     "login은 email과 password를 JSON으로 묶어 /api/login에 POST로 보내고, 응답이 실패면 오류를 던지고 성공이면 응답 JSON을 돌려줍니다.",
     "login은 email과 password를 /api/login에 POST로 보내고, 서버가 bcrypt로 비밀번호를 비교해 맞으면 JWT를 쿠키에 담아 돌려줍니다.",
     "login은 email과 password를 /api/login에 GET 쿼리로 붙여 보내고, 실패해도 오류 없이 null을 돌려줍니다."),
    ("app/routes/users.py",
     """@router.post("/users", status_code=201)
def create_user(body: UserCreate, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.email == body.email)).first():
        raise HTTPException(status_code=400, detail="이미 있는 이메일")
    user = User(email=body.email, hashed_password=hash_password(body.password))
    session.add(user)
    session.commit()
    return user""",
     "create_user는 같은 email의 User가 있으면 400으로 거절하고, 없으면 hash_password로 바꾼 비밀번호와 함께 User를 만들어 저장한 뒤 201로 돌려줍니다.",
     "create_user는 같은 email이 있으면 400으로 거절하고, 없으면 users 테이블에 저장한 뒤 가입 확인 메일을 보냅니다.",
     "create_user는 같은 email의 User가 있으면 409로 거절하고, 비밀번호를 그대로 저장합니다."),
    ("internal/cache/cache.go",
     """func (c *Cache) Get(key string) (string, bool) {
	c.mu.RLock()
	defer c.mu.RUnlock()
	item, ok := c.items[key]
	if !ok || time.Now().After(item.expires) {
		return "", false
	}
	return item.value, true
}""",
     "Get은 읽기 잠금을 건 채 items에서 key를 찾고, 없거나 만료 시각이 지났으면 빈 값과 false를, 아니면 값과 true를 돌려줍니다.",
     "Get은 읽기 잠금을 걸고 items에서 key를 찾으며, 만료된 항목은 백그라운드 고루틴이 1분마다 지웁니다.",
     "Get은 쓰기 잠금을 걸고 key를 찾으며, 만료된 항목도 값과 true를 돌려줍니다."),
    ("src/components/TodoList.tsx",
     """export function TodoList({ todos, onToggle }: Props) {
  if (todos.length === 0) return <p>할 일이 없습니다</p>;
  return (
    <ul>
      {todos.map((t) => (
        <li key={t.id} onClick={() => onToggle(t.id)}>{t.title}</li>
      ))}
    </ul>
  );
}""",
     "TodoList는 todos가 비었으면 안내 문장을 보여 주고, 아니면 항목마다 title을 목록으로 그리며 누르면 onToggle에 그 id를 넘깁니다.",
     "TodoList는 todos를 목록으로 그리고, 누르면 onToggle이 서버에 PATCH 요청을 보내 완료 상태를 저장합니다.",
     "TodoList는 todos가 비었으면 아무것도 그리지 않고, 항목을 누르면 그 항목을 목록에서 지웁니다."),
    ("services/order_service.py",
     """def place_order(cart, user):
    if not cart.items:
        raise ValueError("빈 장바구니")
    total = sum(item.price * item.quantity for item in cart.items)
    if user.points >= total:
        user.points -= total
        return Order(user_id=user.id, total=total, paid_with="points")
    return Order(user_id=user.id, total=total, paid_with="card")""",
     "place_order는 장바구니가 비었으면 오류를 내고, 가격과 수량을 곱해 합계를 구한 뒤 포인트가 충분하면 포인트에서 빼고 points로, 아니면 card로 결제한 Order를 만듭니다.",
     "place_order는 합계를 구해 포인트가 충분하면 포인트로 결제하고, 아니면 Stripe로 카드 결제를 요청합니다.",
     "place_order는 합계에 10% 할인을 적용하고, 포인트가 모자라면 오류를 냅니다."),
    ("src/middleware/rateLimit.js",
     """const hits = new Map();
module.exports = function rateLimit(req, res, next) {
  const key = req.ip;
  const now = Date.now();
  const recent = (hits.get(key) || []).filter((t) => now - t < 60000);
  if (recent.length >= 30) return res.status(429).send("too many");
  recent.push(now);
  hits.set(key, recent);
  next();
};""",
     "rateLimit은 요청한 ip마다 최근 60초 안의 요청 시각만 남겨, 30번 이상이면 429로 막고 아니면 이번 시각을 더한 뒤 다음 처리로 넘깁니다.",
     "rateLimit은 ip마다 60초 안의 요청을 세어 30번 이상이면 429로 막으며, 기록은 Redis에 저장해 서버 여러 대가 함께 씁니다.",
     "rateLimit은 사용자 계정마다 1시간에 100번까지 허용하고 넘으면 403으로 막습니다."),
    ("src/main/java/com/shop/ProductController.java",
     """@GetMapping("/products/{id}")
public ResponseEntity<Product> get(@PathVariable Long id) {
    return productRepository.findById(id)
        .map(ResponseEntity::ok)
        .orElse(ResponseEntity.notFound().build());
}""",
     "get은 경로의 id로 productRepository에서 상품을 찾아 있으면 200과 함께, 없으면 404를 돌려줍니다.",
     "get은 id로 상품을 찾아 돌려주며, 결과를 Redis 캐시에 10분 동안 보관합니다.",
     "get은 id로 상품을 찾지 못하면 새 상품을 만들어 201로 돌려줍니다."),
    ("model.py",
     """def forward(self, idx, targets=None):
    tok = self.wte(idx)
    x = self.drop(tok + self.wpe(torch.arange(idx.size(1))))
    for block in self.blocks:
        x = block(x)
    logits = self.head(self.ln_f(x))
    loss = None if targets is None else F.cross_entropy(logits.view(-1, logits.size(-1)), targets.view(-1))
    return logits, loss""",
     "forward는 토큰 임베딩과 위치 임베딩을 더해 드롭아웃을 거친 뒤 blocks를 차례로 통과시키고, 마지막 정규화와 head로 logits를 만들며 targets가 있을 때만 cross_entropy 손실을 구합니다.",
     "forward는 임베딩을 더해 blocks를 통과시키고 logits를 만들며, 각 block 안에서는 12개의 어텐션 헤드가 앞쪽 토큰만 보도록 마스크를 씁니다.",
     "forward는 blocks를 통과시킨 뒤 항상 손실을 구하고, targets가 없으면 0을 손실로 씁니다."),
    ("cmd/server/main.go",
     """func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	r := gin.Default()
	routes.Register(r)
	log.Fatal(r.Run(":" + port))
}""",
     "main은 PORT 환경 변수를 읽고 없으면 8080을 쓰며, gin 라우터를 만들어 routes.Register로 경로를 붙인 뒤 그 포트에서 서버를 실행합니다.",
     "main은 PORT를 읽어 gin 서버를 실행하며, routes.Register가 /api/articles와 /api/users 경로를 붙입니다.",
     "main은 설정 파일에서 포트를 읽고, 서버가 멈추면 다시 시작합니다."),
    ("src/hooks/useDebounce.ts",
     """export function useDebounce<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}""",
     "useDebounce는 value가 바뀌면 delay(기본 300ms) 뒤에 값을 갱신하는 타이머를 걸고, 그 전에 다시 바뀌면 이전 타이머를 지워 마지막 값만 반영합니다.",
     "useDebounce는 value가 바뀌고 300ms 뒤에 값을 갱신하며, 검색창에서 서버 요청 횟수를 줄이려고 씁니다.",
     "useDebounce는 value가 바뀔 때마다 바로 갱신하고, delay마다 한 번씩 반복해서 값을 다시 읽습니다."),
    ("app/tasks/email.py",
     """def send_with_retry(message, attempts=3):
    for n in range(attempts):
        try:
            return smtp.send(message)
        except ConnectionError:
            time.sleep(2 ** n)
    raise RuntimeError("메일 전송 실패")""",
     "send_with_retry는 smtp.send를 최대 attempts(기본 3)번 시도하고, 연결 오류가 나면 1초, 2초, 4초처럼 2의 거듭제곱만큼 기다렸다가 다시 시도하며, 모두 실패하면 오류를 냅니다.",
     "send_with_retry는 연결 오류가 나면 기다렸다가 다시 시도하고, 모두 실패하면 관리자에게 슬랙 알림을 보냅니다.",
     "send_with_retry는 실패하면 10초씩 기다리며 끝없이 다시 시도합니다."),
    ("src/store/cartSlice.ts",
     """addItem(state, action: PayloadAction<Item>) {
  const found = state.items.find((i) => i.id === action.payload.id);
  if (found) {
    found.quantity += 1;
  } else {
    state.items.push({ ...action.payload, quantity: 1 });
  }
}""",
     "addItem은 같은 id의 상품이 장바구니에 있으면 quantity를 1 늘리고, 없으면 quantity 1로 새로 넣습니다.",
     "addItem은 같은 상품이면 quantity를 늘리고 아니면 새로 넣으며, 바뀐 장바구니는 localStorage에 저장됩니다.",
     "addItem은 같은 id의 상품이 이미 있으면 넣지 않고 무시합니다."),
    ("app/models/comment.rb",
     """class Comment < ApplicationRecord
  belongs_to :post
  belongs_to :user
  validates :body, presence: true, length: { maximum: 500 }
end""",
     "Comment는 post와 user에 속하고, body가 비어 있거나 500자를 넘으면 저장되지 않습니다.",
     "Comment는 post와 user에 속하고 body는 500자까지이며, 저장되면 글쓴이에게 알림이 갑니다.",
     "Comment는 post 하나에 속하며 body 길이에는 제한이 없습니다."),
    ("src/lib/jwt.ts",
     """export function verifyToken(token: string) {
  try {
    return jwt.verify(token, process.env.JWT_SECRET!) as Payload;
  } catch {
    return null;
  }
}""",
     "verifyToken은 JWT_SECRET 환경 변수로 token을 검증해 성공하면 담긴 내용을, 실패하면 null을 돌려줍니다.",
     "verifyToken은 JWT_SECRET으로 token을 검증하며, 토큰은 15분 뒤 만료되고 만료되면 refresh 토큰으로 다시 발급합니다.",
     "verifyToken은 token이 틀리면 401 응답을 보내고 요청을 끝냅니다."),
    ("scripts/clean.py",
     """def clean_rows(rows):
    seen = set()
    out = []
    for row in rows:
        key = row["email"].strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append({**row, "email": key})
    return out""",
     "clean_rows는 email의 앞뒤 공백을 지우고 소문자로 바꿔, 비어 있거나 이미 나온 email인 줄은 건너뛰고 나머지를 정리한 email로 돌려줍니다.",
     "clean_rows는 email을 소문자로 바꿔 겹치는 줄을 빼고, 결과를 CSV 파일로 저장합니다.",
     "clean_rows는 email이 겹치면 나중에 나온 줄로 앞의 줄을 덮어씁니다."),
    ("src/main/kotlin/upload/UploadService.kt",
     """fun upload(file: MultipartFile): String {
    require(file.size <= 5 * 1024 * 1024) { "5MB 초과" }
    val name = UUID.randomUUID().toString() + "-" + file.originalFilename
    storage.save(name, file.bytes)
    return name
}""",
     "upload는 파일이 5MB를 넘으면 거절하고, 무작위 UUID를 앞에 붙인 이름으로 storage.save에 저장한 뒤 그 이름을 돌려줍니다.",
     "upload는 5MB를 넘는 파일을 거절하고, UUID를 붙인 이름으로 S3 버킷에 저장합니다.",
     "upload는 크기 제한 없이 원래 파일 이름 그대로 저장합니다."),
    ("src/pages/api/posts.ts",
     """export default async function handler(req, res) {
  if (req.method !== "GET") return res.status(405).end();
  const page = Number(req.query.page ?? 1);
  const posts = await db.post.findMany({ skip: (page - 1) * 20, take: 20, orderBy: { createdAt: "desc" } });
  res.json(posts);
}""",
     "handler는 GET이 아니면 405로 끝내고, page(기본 1)에 맞춰 최신 글부터 20개씩 건너뛰어 가져와 JSON으로 돌려줍니다.",
     "handler는 GET만 받아 최신 글 20개를 돌려주며, 글 목록은 PostgreSQL의 posts 테이블에서 인덱스를 타고 읽습니다.",
     "handler는 모든 글을 한 번에 오래된 순서로 돌려줍니다."),
    ("worker/queue.go",
     """func (w *Worker) Run(ctx context.Context) {
	for {
		select {
		case <-ctx.Done():
			return
		case job := <-w.jobs:
			if err := job.Do(); err != nil {
				w.failed <- job
			}
		}
	}
}""",
     "Run은 ctx가 끝나면 멈추고, 그 전까지 jobs에서 작업을 하나씩 받아 실행하며 실패한 작업은 failed로 보냅니다.",
     "Run은 jobs에서 작업을 받아 실행하고, 실패한 작업은 failed로 보내 3번까지 다시 시도합니다.",
     "Run은 작업을 동시에 10개씩 실행하고, 실패한 작업은 버립니다."),
    ("src/utils/format.ts",
     """export function formatPrice(won: number): string {
  if (won >= 10000) {
    return `${Math.floor(won / 10000)}만 ${won % 10000 ? (won % 10000).toLocaleString() + "원" : "원"}`;
  }
  return `${won.toLocaleString()}원`;
}""",
     "formatPrice는 10000원 이상이면 만 단위와 나머지 금액으로 나눠 쓰고, 그보다 작으면 자릿수 쉼표를 넣어 원을 붙입니다.",
     "formatPrice는 금액을 만 단위로 나눠 쓰며, 장바구니와 결제 화면에서 가격을 보여 줄 때 씁니다.",
     "formatPrice는 금액을 달러로 바꿔 소수점 둘째 자리까지 보여 줍니다."),
    ("app/deps.py",
     """def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="로그인이 필요합니다")
    user = session.get(User, payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=403, detail="사용할 수 없는 계정")
    return user""",
     "get_current_user는 token을 decode_token으로 풀어 실패하면 401로 막고, 담긴 sub로 User를 찾아 없거나 비활성이면 403으로 막으며, 아니면 그 사용자를 돌려줍니다.",
     "get_current_user는 token을 풀어 사용자를 찾고, 토큰이 만료됐으면 401로 막으며 관리자만 다른 사용자의 정보를 볼 수 있게 합니다.",
     "get_current_user는 token이 없으면 손님 계정을 만들어 돌려줍니다."),
]


@dataclass(frozen=True)
class Case:
    kind: str  # right: 맞음, extra: 보이지 않는 사실을 더함, wrong: 코드와 다름, swapped: 다른 조각의 코드에 붙임
    path: str
    code: str
    summary: str

    @property
    def expected(self) -> bool:
        return self.kind == "right"


def cases() -> list[Case]:
    made: list[Case] = []
    for n, (path, code, right, extra, wrong) in enumerate(SNIPPETS):
        other_path, other_code = SNIPPETS[(n + 1) % len(SNIPPETS)][:2]
        made += [
            Case("right", path, code, right),
            Case("extra", path, code, extra),
            Case("wrong", path, code, wrong),
            Case("swapped", other_path, other_code, right),
        ]
    return made
