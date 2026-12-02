import { allNodes, project } from "@/lib/data";

export function Summary({ known, go }: { known: Set<string>; go: (path: string[]) => void }) {
  const nodes = allNodes();
  const remaining = nodes.flatMap(({ node, path }) =>
    node.questions.filter((q) => !known.has(q.id)).map((q) => ({ q, path, where: node.name }))
  );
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
        <h2>아직 준비 안 된 질문 {remaining.length}개</h2>
        {remaining.length === 0 ? (
          <p>모든 질문을 준비했습니다. 이제 소리 내어 한 번 더 답해 보세요.</p>
        ) : (
          <ul className="todo">
            {remaining.map(({ q, path, where }) => (
              <li key={q.id}>
                <button onClick={() => go(path)}>
                  <span>{q.q}</span>
                  <small>{where}</small>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </article>
  );
}
