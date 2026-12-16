# API 명세: 분석 입력·속도, 로그인·계정

공통 규칙(JSON 이름, 오류 형식, 로그인 쿠키)과 API 목록은 [api.md](api.md)에 있습니다. 이 문서는 정보남 담당입니다.

## 로그인 (FR-25~27, FR-22)

`{provider}`는 `github`, `google`, `kakao`입니다.

| 메서드와 경로 | 내용 |
| --- | --- |
| `GET /api/auth/{provider}/login` | 제공사 화면으로 이동. 콜백이 끝나면 그 제공사 계정으로 로그인됨(이전 세션은 닫음). 비공개 저장소는 GitHub 계정만 지원하고 Google·카카오 계정은 지원하지 않음. GitHub은 평소 `read:user`만 받고, `?repo=1`이면 비공개 저장소 권한도 받음: GitHub App이 설정돼 있으면 App(고른 저장소만 읽기 전용)으로, 없으면 `repo` 권한으로. App을 아직 설치하지 않았으면 콜백이 저장소를 고르는 GitHub 화면으로 보내고, 고른 뒤 같은 콜백으로 돌아옴 |
| `GET /api/auth/{provider}/callback` | 처음이면 가입(FR-26), 세션 쿠키를 심고 `FRONTEND_BASE_URL`로 이동. 실패하면 `?loginError=1`을 붙임 |
| `POST /api/auth/logout` | 204 |
| `GET /api/me` | 200 `Me`, 로그인하지 않았으면 401 |
| `DELETE /api/me` | 탈퇴, 계정 정보 삭제, 204 (FR-27) |

```ts
type Me = {
  id: string;
  name: string;
  provider: "github" | "google" | "kakao";
  /** 비공개 저장소를 읽을 수 있는 GitHub 연결이 있는지. GitHub가 실제로 `repo` 권한을 준 경우만 true */
  githubRepoAccess: boolean;
  /** 관리자 페이지를 볼 수 있는지. 서버의 `ADMIN_USERS`에 `id`가 있으면 true */
  admin: boolean;
};
```

백엔드와 AI의 접점은 `backend/core/auth.py` 하나입니다.

```python
@dataclass(frozen=True)
class CurrentUser:
    id: str
    github_token: str | None   # 비공개 저장소를 읽을 때만 사용

def get_current_user() -> CurrentUser | None   # FastAPI 의존성, 로그인 전이면 None
```

지금은 항상 `None`을 돌려줍니다. 백엔드 담당이 세션 쿠키를 읽도록 구현하며, 이름과 형식은 유지합니다. 토큰은 응답, 로그, 분석 결과, PDF에 넣지 않습니다.

## POST /api/projects (FR-01, FR-02, FR-22)

요청 `{ "sourceUrl": "https://github.com/owner/repo" }`

성공 201 `{ "id": "문자열", "sourceUrl": "https://github.com/owner/repo", "private": false }` (`private`는 예정)

| 상태 | 경우 |
| --- | --- |
| 422 | GitHub 저장소 주소 형식이 아님 |
| 401 | 저장소를 찾을 수 없고 로그인하지 않음 (비공개라면 로그인 필요) |
| 404 | 로그인했지만 저장소가 없거나 권한이 없음 |
| 502 | GitHub 확인에 실패 |

`sourceUrl`은 `https://`로 시작해야 합니다. 화면에서 `github.com/...`만 입력하면 프론트가 `https://`를 붙입니다.

## POST /api/analyses (FR-03, FR-08, FR-22)

요청 `{ "sourceUrl": "https://github.com/owner/repo" }`

성공 202 `AnalysisJob`

| 상태 | 경우 |
| --- | --- |
| 422 | 주소 형식 오류 |
| 401 | 로그인하지 않음 (분석은 LLM 비용이 들어 로그인한 사람만, 2026-12-15) |
| 404 | 저장소가 없거나 권한이 없음 |
| 413 | 저장소가 크기 한도를 넘음 |
| 429 | 요청 한도 초과 또는 대기열이 가득 참 |
| 502 | GitHub 확인에 실패 |

## POST /api/analyses/upload (FR-01)

`multipart/form-data`, 필드 이름 `file`(zip). 성공 202 `AnalysisJob`

| 상태 | 경우 |
| --- | --- |
| 401 | 로그인하지 않음. 파일을 받기 전에 거절 |
| 422 | zip이 아니거나, 깨졌거나, 분석할 파일이 없음 |
| 413 | 크기, 파일 수 또는 압축률 한도 초과 |
| 429 | 요청 한도 초과 또는 대기열이 가득 참 |

## 제한값

시작값이며 샘플 저장소로 확인해 조정합니다. 파일 관련 값은 `node_modules`, `.git`, `dist`, `build`를 제외한 뒤의 기준입니다.

| 항목 | 값 |
| --- | --- |
| zip 업로드 크기 | 30MB |
| 압축을 푼 총 크기 | 100MB |
| 압축률 | 100배를 넘으면 거절 |
| 전체 파일 수 | 3,000개 |
| 분석 대상 소스 파일 수 | 500개 |
| 파일 하나 | 1MB를 넘으면 분석에서 제외 |
| GitHub 저장소 크기 | 약 50MB (내려받기 전에 API로 확인) |
| 분석 시간 | 5분 |
| 동시 분석 | 3개 |
| 대기열 | 10개 |

한도를 넘으면 `detail`에 이유와 해결 방법을 함께 적습니다. 예: "node_modules를 빼고 다시 압축해 주세요".

## GET /api/analyses/{id}

성공 200 `AnalysisJob`. 404는 서버가 모르는 id입니다(재시작 등). 프론트는 분석을 다시 요청하도록 안내합니다. 비공개 저장소의 작업은 요청한 본인에게만 보여 주고, 다른 사람에게는 404를 돌려줍니다(NFR-06).

서버는 내려받은 코드와 작업 폴더를 분석이 끝나는 즉시 삭제합니다. 결과는 프론트가 받아 갈 수 있도록 메모리에만 최대 10분 두었다가 버립니다.

```ts
type AnalysisJob = {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  /** queued일 때 대기 순번(1부터), 그 밖에는 null */
  queuePosition: number | null;
  /** 0 파일 구조 읽는 중, 1 기능 찾는 중, 2 실행 흐름과 설명 만드는 중, 3 전체 소개와 면접 질문 만드는 중 */
  step: 0 | 1 | 2 | 3;
  /** failed일 때만 */
  error: string | null;
  /** done일 때만 */
  result: Analysis | null;
};

type Analysis = {
  id: string;
  createdAt: string;                   // ISO 8601
  source: {
    type: "github" | "zip";
    name: string;                      // 저장소 이름 또는 zip 파일 이름
    url: string | null;                // zip이면 null
    private: boolean;                  // zip은 true
    commit: string | null;             // 분석한 커밋 번호 40자. zip처럼 알 수 없으면 null (2026-12-15, 이우영 제안)
  };
  map: MapNode;
  interview: InterviewItem[];
};
```

## DELETE /api/analyses/{id} (FR-23)

분석을 취소합니다. 대기 중이거나 실행 중인 작업을 멈추고, 서버의 작업 폴더와 결과를 지웁니다. 끝난 작업의 결과를 지울 때도 씁니다.

성공 204. 서버가 모르는 id는 404이며, 취소한 뒤의 `GET`도 404입니다.

## 버그 제보 (FR-28, 2차 초안)

`POST /api/bug-reports`. 단계가 오면 백엔드 담당이 상세화합니다.

## 선택 동의: GET·PUT /api/me/consent

```ts
type Consent = { keepText: boolean; training: boolean };  // 기본은 둘 다 false
```

- 로그인해야 합니다(401). `training`은 `keepText`가 true일 때만 켜집니다.
- `keepText`를 끄면 그 사용자의 보관된 질문과 답변을 바로 지웁니다. `DELETE /api/me`(탈퇴)도 모두 지웁니다.
- 보관은 `POST /api/ask`와 `POST /api/interview/evaluate`의 요청에 `store: true`가 있고, 로그인했고, `keepText`에 동의했을 때만 합니다. 화면은 공개 저장소를 분석할 때 사용자가 그 프로젝트의 보관을 고른 경우에만 `store: true`를 보냅니다(zip과 비공개 저장소는 보내지 않음).
- 보관한 내용은 철회하지 않아도 1년 뒤 지웁니다.
- 보관하는 것: 질문, 답변, 판정 결과와 인용문. 코드, 경로, 저장소 이름은 보관하지 않습니다. 소유자는 사용자 id의 해시로만 적습니다.
