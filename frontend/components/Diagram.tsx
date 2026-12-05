import type { MapNode } from "@/lib/types";
import { allNodes } from "@/lib/data";

export function Diagram({
  node,
  known,
  focus,
  onOpen,
}: {
  node: MapNode;
  known: Set<string>;
  focus?: string;
  onOpen: (id: string) => void;
}) {
  const children = node.children ?? [];
  const byId = new Map(children.map((c) => [c.id, c]));
  const edges = (node.edges ?? []).filter((e) => byId.has(e.from) && byId.has(e.to));

  return (
    <div className="diagram" data-count={children.length}>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {edges.map((e) => {
          const a = byId.get(e.from)!.pos;
          const b = byId.get(e.to)!.pos;
          return <line key={e.from + e.to} x1={a.x} y1={a.y} x2={b.x} y2={b.y} vectorEffect="non-scaling-stroke" />;
        })}
      </svg>

      {edges.map((e) => {
        const a = byId.get(e.from)!.pos;
        const b = byId.get(e.to)!.pos;
        return (
          <span
            key={e.from + e.to}
            className="edge-label"
            style={{ left: (a.x + b.x) / 2 + "%", top: (a.y + b.y) / 2 + "%" }}
          >
            {e.label}
          </span>
        );
      })}

      {children.map((c) => {
        const qs = allNodes(c).flatMap((n) => n.node.questions);
        const done = qs.filter((q) => known.has(q.id)).length;
        return (
          <button
            key={c.id}
            className="block"
            data-id={c.id}
            data-focus={focus === c.id}
            style={{ left: c.pos.x + "%", top: c.pos.y + "%" }}
            onClick={() => onOpen(c.id)}
          >
            <strong>{c.name}</strong>
            <span className="tech">{c.tech}</span>
            <span className="desc">{c.summary}</span>
            <span className="meter">
              <i style={{ width: (done / qs.length) * 100 + "%" }} />
            </span>
            <span className="count">
              질문 {qs.length}개 중 {done}개 준비됨
            </span>
          </button>
        );
      })}

      {edges.length > 0 && (
        <ul className="edge-list">
          {edges.map((e) => (
            <li key={e.from + e.to}>
              {byId.get(e.from)!.name} → {byId.get(e.to)!.name}: {e.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
