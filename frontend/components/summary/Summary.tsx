import { allNodes, project } from "@/lib/mock/data";

export function Summary({ known, go }: { known: Set<string>; go: (path: string[]) => void }) {
  const nodes = allNodes();
  const questions = nodes.flatMap(({ node, path }) => node.questions.map((q) => ({ q, path, where: node.name })));
  const ready = questions.filter(({ q }) => known.has(q.id)).length;
  const decisions = nodes.filter(({ node }) => node.why);

  return (
    <article className="summary">
      <h1>면접 전 요약</h1>

      <section>
        <h2>1분 소개</h2>
        <p className="pitch">{project.pitch}</p>
      </section>

      <section>
        <h2>선택의 이유</h2>
        {decisions.map(({ node, path }) => (
          <div className="decision" key={node.id}>
            <h3>
              <button className="link" onClick={() => go(path)}>{node.name}</button>: {node.why!.choice}
            </h3>
            <dl>
              <dt>대안</dt>
              <dd>{node.why!.alternative}</dd>
              <dt>한계</dt>
              <dd>{node.why!.limit}</dd>
            </dl>
          </div>
        ))}
      </section>

      <section>
        <h2>모의 면접 질문 {questions.length}개</h2>
        <p className="hint">
          {ready === questions.length
            ? "모든 질문을 준비했습니다. 이제 소리 내어 한 번 더 답해 보세요."
            : `${ready}개 준비됨. 누르면 그 질문이 있는 화면으로 갑니다.`}
        </p>
        <ul className="todo">
          {questions.map(({ q, path, where }) => (
            <li key={q.id} data-ready={known.has(q.id)}>
              <button type="button" onClick={() => go(path)}>
                <span>{q.q}</span>
                <small>{known.has(q.id) ? "준비됨, " : ""}{where}</small>
              </button>
            </li>
          ))}
        </ul>
      </section>
    </article>
  );
}
