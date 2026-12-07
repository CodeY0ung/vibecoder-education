"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { AdminAudit, AdminSummary } from "@/lib/types";
import type { User } from "../account/Login";

const PERIODS = [7, 30, 90];
const TARGETS: Record<string, string> = { ask: "질문 도우미 답변", evaluate: "면접 판정" };
const REASONS: Record<string, string> = { wrong: "내용이 틀림", vague: "뜻이 모호함", hard: "너무 어려움", slow: "너무 느림", other: "그 밖" };
const ASK: Record<string, string> = { answer: "근거로 답함", noEvidence: "근거 없음", guess: "추정으로 답함", error: "오류" };

const num = (n: number | null | undefined) => (n === null || n === undefined ? "-" : n.toLocaleString("ko-KR"));
const pct = (n: number | null | undefined) => (n === null || n === undefined ? "-" : Math.round(n * 100) + "%");
const sec = (ms: number | null | undefined) => (ms === null || ms === undefined ? "-" : (ms / 1000).toFixed(1) + "초");

function Tile({ label, value }: { label: string; value: string }) {
  return (
    <div className="tile">
      <b>{value}</b>
      <span>{label}</span>
    </div>
  );
}

function Rows({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  if (!rows.length) return <p className="empty">아직 기록이 없어요.</p>;
  return (
    <table>
      <thead>
        <tr>{head.map((h, i) => <th key={h} className={i ? "n" : undefined}>{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={String(row[0])}>
            {row.map((cell, i) => <td key={i} className={i ? "n" : undefined}>{cell}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** 사용 지표를 보는 화면. 숫자만 보여 주고 바꾸는 기능은 없다. */
export function Admin({ user }: { user: User | null }) {
  const [days, setDays] = useState(7);
  const [data, setData] = useState<AdminSummary | null>(null);
  const [audits, setAudits] = useState<AdminAudit[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user?.admin) return;
    setError("");
    api<AdminSummary>(`/api/admin/summary?days=${days}`)
      .then(setData)
      .then(() => api<AdminAudit[]>("/api/admin/audits"))
      .then(setAudits)
      .catch((e) => setError(e instanceof Error ? e.message : "불러오지 못했어요."));
  }, [days, user]);

  if (!user?.admin)
    return (
      <main className="admin">
        <div className="admin-head"><h1>관리자 페이지</h1></div>
        <p>{user ? "관리자 계정만 볼 수 있어요." : "관리자 계정으로 로그인해야 볼 수 있어요."}</p>
        <p><a className="link" href={user ? "#" : "#/login"}>{user ? "처음으로" : "로그인"}</a></p>
      </main>
    );

  const a = data?.analysis;
  return (
    <main className="admin">
      <div className="admin-head">
        <h1>관리자 페이지</h1>
        <div className="modes" role="group" aria-label="기간">
          {PERIODS.map((p) => (
            <button key={p} type="button" aria-pressed={days === p} onClick={() => setDays(p)}>최근 {p}일</button>
          ))}
        </div>
        <a className="link" href="#">서비스로 돌아가기</a>
      </div>
      <p>사용 횟수와 걸린 시간 같은 숫자만 모읍니다. 계정, 저장소 이름, 코드, 질문과 답변 내용은 저장하지 않습니다. 날짜는 UTC 기준입니다.</p>
      {error && <p className="error" role="alert">{error}</p>}

      {data && a && (
        <>
          <section>
            <h2>개요</h2>
            <div className="tiles">
              <Tile label="분석 요청" value={num(a.total)} />
              <Tile label="분석 성공률" value={pct(a.total ? a.done / a.total : null)} />
              <Tile label="로그인" value={num(data.journey.logins)} />
              <Tile label="질문 도우미 질문" value={num(data.ask.total)} />
              <Tile label="면접 답변 판정" value={num(data.interview.evaluations)} />
              <Tile label="튜토리얼 시작" value={num(data.journey.tourStarts)} />
            </div>
            <h3>날짜별</h3>
            <Rows
              head={["날짜", "분석", "로그인", "질문", "판정", "튜토리얼"]}
              rows={data.daily.map((d) => [d.day, d.analyses, d.logins, d.asks, d.evaluations, d.tours])}
            />
          </section>

          <section>
            <h2>분석</h2>
            <div className="tiles">
              <Tile label="성공" value={num(a.done)} />
              <Tile label="실패" value={num(a.failed)} />
              <Tile label="취소" value={num(a.canceled)} />
              <Tile label="평균 시간" value={a.avgSeconds === null ? "-" : a.avgSeconds + "초"} />
              <Tile label="가장 오래 걸린 분석" value={a.maxSeconds === null ? "-" : a.maxSeconds + "초"} />
              <Tile label="근거가 확인된 단계" value={pct(a.provenShare)} />
              <Tile label="GitHub 주소" value={num(a.github)} />
              <Tile label="zip·폴더" value={num(a.zip)} />
              <Tile label="비공개 저장소" value={num(a.private)} />
              <Tile label="평균 파일 수" value={num(a.avgFiles)} />
              <Tile label="평균 기능 수" value={num(a.avgFeatures)} />
              <Tile label="평균 질문 수" value={num(a.avgQuestions)} />
            </div>
            <h3>실패 이유</h3>
            <Rows head={["이유 코드", "횟수"]} rows={a.failures.map((f) => [f.reason, f.count])} />
            <h3>많이 올라온 파일 확장자 (저장소마다 상위 3개)</h3>
            <Rows head={["확장자", "저장소 수", "파일 수"]} rows={data.extensions.map((e) => [e.ext, e.repos, e.files])} />
          </section>

          <section>
            <h2>LLM 사용량</h2>
            <div className="tiles">
              <Tile label="호출" value={num(data.llm.calls)} />
              <Tile label="실패" value={num(data.llm.failed)} />
              <Tile label="입력 토큰" value={num(data.llm.inputTokens)} />
              <Tile label="출력 토큰" value={num(data.llm.outputTokens)} />
              <Tile label="평균 응답 시간" value={sec(data.llm.avgMs)} />
            </div>
            <h3>effort별</h3>
            <Rows
              head={["effort", "호출", "실패", "입력 토큰", "출력 토큰", "평균 시간"]}
              rows={data.llm.byEffort.map((e) => [e.effort, num(e.calls), num(e.failed), num(e.inputTokens), num(e.outputTokens), sec(e.avgMs)])}
            />
          </section>

          <section>
            <h2>면접관 모드와 질문 도우미</h2>
            <div className="tiles">
              <Tile label="답변 판정" value={num(data.interview.evaluations)} />
              <Tile label="판정 실패" value={num(data.interview.failed)} />
              <Tile label="판정 평균 시간" value={sec(data.interview.avgMs)} />
              <Tile label="핵심을 짚은 비율" value={pct(data.interview.hitRate)} />
              <Tile label="끝까지 본 면접" value={num(data.interview.sessions)} />
              <Tile label="도우미 평균 시간" value={sec(data.ask.avgMs)} />
            </div>
            <h3>질문 도우미 답변 결과</h3>
            <Rows head={["결과", "횟수"]} rows={data.ask.byStatus.map((s) => [ASK[s.status] ?? s.status, s.count])} />
            <h3>사용자 평가</h3>
            <Rows
              head={["대상", "도움 됨", "아쉬움", "아쉬운 이유"]}
              rows={data.feedback.map((f) => [
                TARGETS[f.target] ?? f.target, f.up, f.down,
                f.reasons.map((r) => `${REASONS[r.reason] ?? r.reason} ${r.count}`).join(", ") || "-",
              ])}
            />
          </section>

          <section>
            <h2>사용 흐름</h2>
            <div className="tiles">
              <Tile label="튜토리얼 시작" value={num(data.journey.tourStarts)} />
              <Tile label="튜토리얼 완료" value={num(data.journey.tourFinished)} />
              <Tile label="예시 프로젝트 열기" value={num(data.journey.exampleOpens)} />
              <Tile label="로그인 성공" value={num(data.journey.logins)} />
              <Tile label="로그인 실패" value={num(data.journey.loginFailures)} />
              <Tile label="PDF로 저장" value={num(data.journey.pdfExports)} />
            </div>
            <h3>튜토리얼을 그만둔 단계</h3>
            <Rows head={["단계", "횟수"]} rows={data.journey.tourExits.map((t) => [t.step + "단계", t.count])} />
          </section>

          <section>
            <h2>관리자 기록</h2>
            <Rows
              head={["시각", "관리자", "한 일"]}
              rows={audits.map((x) => [new Date(x.at).toLocaleString("ko-KR"), x.actor, x.action])}
            />
          </section>
        </>
      )}
    </main>
  );
}
