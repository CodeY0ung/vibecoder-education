import type { Architecture, MapNode } from "@/lib/types";

/** 첫 화면: 큰 구조를 보여 주고, 기능을 고르게 한다. */
export function Overview({ node, onOpen }: { node: MapNode; onOpen: (id: string) => void }) {
  return (
    <>
      {node.architecture && <Blueprint data={node.architecture} />}
      <section className="features">
        <h2>기능별 흐름</h2>
        <p className="hint">기능을 누르면 화면에서 서버까지 코드가 실행되는 순서를 봅니다.</p>
        <ul>
          {node.children?.map((c) => (
            <li key={c.id}>
              <button type="button" data-id={c.id} onClick={() => onOpen(c.id)}>
                <strong>{c.name}</strong>
                <span>{c.summary}</span>
                <small>{c.children?.map((step) => step.name).join(" → ")}</small>
              </button>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}

function Blueprint({ data }: { data: Architecture }) {
  const layers = [...new Set(data.parts.map((p) => p.layer))].sort((a, b) => a - b);
  const name = (id: string) => data.parts.find((p) => p.id === id)?.name ?? id;
  return (
    <section className="blueprint" aria-label="전체 구조">
      <h2>전체 구조</h2>
      <div className="layers">
        {layers.map((layer) => (
          <ul key={layer}>
            {data.parts
              .filter((p) => p.layer === layer)
              .map((p) => (
                <li key={p.id}>
                  {data.links
                    .filter((l) => l.to === p.id)
                    .map((l) => (
                      <em key={l.from}>
                        {name(l.from)}에서 {l.label}
                      </em>
                    ))}
                  <strong>{p.name}</strong>
                  <small>{p.tech}</small>
                  <p>{p.summary}</p>
                </li>
              ))}
          </ul>
        ))}
      </div>
    </section>
  );
}
