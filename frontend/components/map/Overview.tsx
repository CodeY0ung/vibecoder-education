"use client";

import { useEffect, useState, type ReactNode } from "react";
import type { Architecture, MapNode, Side } from "@/lib/types";
import { sideOf, SIDE_NAMES } from "./sides";

type Tab = "structure" | "features" | "explain";
const TAB_KEY = "vibeon-overview-tab";
const TABS: { id: Tab; name: string }[] = [
  { id: "structure", name: "전체 구조" },
  { id: "features", name: "기능 흐름" },
  { id: "explain", name: "설명" },
];

/** 분석 결과의 첫 화면: 전체 구조, 기능 흐름, 설명을 탭으로 나눈다. */
export function Overview({
  node,
  onOpen,
  explain,
  showExplain,
}: {
  node: MapNode;
  onOpen: (id: string) => void;
  explain: ReactNode;
  showExplain?: boolean; // 음성 설명이 설명 부분을 가리키면 그 탭을 연다
}) {
  // 기능에 들어갔다가 돌아와도 보던 탭이 그대로 열리게, 고른 탭을 이 탭(브라우저 창)에만 기억한다
  const [tab, setTabState] = useState<Tab>(() => {
    const saved = typeof window === "undefined" ? null : sessionStorage.getItem(TAB_KEY);
    return TABS.some((t) => t.id === saved) ? (saved as Tab) : node.architecture ? "structure" : "features";
  });
  const setTab = (next: Tab) => {
    setTabState(next);
    sessionStorage.setItem(TAB_KEY, next);
  };
  useEffect(() => {
    if (showExplain) setTabState("explain");
  }, [showExplain]);

  return (
    <>
      <div className="overview-tabs" role="tablist" aria-label="첫 화면 보기">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setTab(t.id)}
          >
            {t.name}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "structure" &&
          (node.architecture ? <Blueprint data={node.architecture} /> : <p className="empty-note">전체 구조를 만들지 못했어요.</p>)}
        {tab === "features" && <Features node={node} onOpen={onOpen} />}
        {tab === "explain" && explain}
      </div>
    </>
  );
}

function Features({ node, onOpen }: { node: MapNode; onOpen: (id: string) => void }) {
  return (
    <section className="features">
      <p className="hint">
        사용자가 서비스를 쓰는 순서대로 이었어요. 화살표는 데이터가 아니라 쓰는 순서예요. 기능을 누르면 화면에서 서버,
        저장소까지 데이터가 가는 길을 봅니다.
      </p>
      <ol className="flow-chain">
        {(node.children ?? []).map((c, i) => (
          <li key={c.id}>
            <button type="button" data-id={c.id} onClick={() => onOpen(c.id)}>
              <b aria-hidden>{i + 1}</b>
              <span className="chain-text">
                <strong>
                  {c.name}
                  {c.inferred && <i title="설명의 일부를 코드로 확인하지 못했어요">추정</i>}
                </strong>
                <span>{c.summary}</span>
              </span>
              <Reach feature={c} />
            </button>
          </li>
        ))}
      </ol>
    </section>
  );
}

/** 이 기능의 데이터가 거치는 칸 */
function Reach({ feature }: { feature: MapNode }) {
  const seen = new Set<Side>((feature.children ?? []).map(sideOf));
  for (const g of feature.segments ?? []) {
    if (g.fromSide === "store" || g.toSide === "store") seen.add("store");
  }
  return (
    <span className="reach" aria-label="거치는 곳">
      {(["client", "server", "store"] as Side[]).map((s) => (
        <span key={s} data-on={seen.has(s)}>
          {SIDE_NAMES[s]}
        </span>
      ))}
    </span>
  );
}

const LAYER_NAMES: Record<number, string> = { 1: "화면", 2: "서버", 3: "저장소와 외부 서비스" };

/** 전체 구조: 화면, 서버, 저장소 층을 위에서 아래로 쌓고, 층 사이에 무엇을 주고받는지 적는다. */
function Blueprint({ data }: { data: Architecture }) {
  const layers = [...new Set(data.parts.map((p) => p.layer))].sort((a, b) => a - b);
  const layerOf = (id: string) => data.parts.find((p) => p.id === id)?.layer;
  const name = (id: string) => data.parts.find((p) => p.id === id)?.name ?? id;
  return (
    <section className="blueprint" aria-label="전체 구조">
      <ol className="flow-chain layer-chain">
        {layers.map((layer, n) => {
          // 위 층과 이 층 사이의 연결 (어느 방향이든)
          const between =
            n === 0
              ? []
              : data.links.filter((l) => {
                  const pair = [layerOf(l.from), layerOf(l.to)];
                  return pair.includes(layers[n - 1]) && pair.includes(layer);
                });
          return (
            <li key={layer}>
              {n > 0 && (
                <ul className="layer-links" aria-label="층 사이에 주고받는 것">
                  {between.map((l) => (
                    <li key={l.from + l.to + l.label}>
                      {name(l.from)} → {name(l.to)}: {l.label}
                    </li>
                  ))}
                </ul>
              )}
              <div className="layer-box">
                <h3>{LAYER_NAMES[layer] ?? `${layer}층`}</h3>
                <ul>
                  {data.parts
                    .filter((p) => p.layer === layer)
                    .map((p) => (
                      <li key={p.id}>
                        <strong>{p.name}</strong>
                        <small>{p.tech}</small>
                        <p>{p.summary}</p>
                      </li>
                    ))}
                </ul>
              </div>
            </li>
          );
        })}
      </ol>
      {(() => {
        // 이웃하지 않은 층끼리의 연결과 같은 층 안의 연결은 아래에 따로 적는다
        const near = (a?: number, b?: number) => a !== undefined && b !== undefined && Math.abs(layers.indexOf(a) - layers.indexOf(b)) === 1;
        const rest = data.links.filter((l) => !near(layerOf(l.from), layerOf(l.to)));
        return (
          rest.length > 0 && (
            <ul className="layer-links layer-rest" aria-label="그 밖의 연결">
              {rest.map((l) => (
                <li key={l.from + l.to + l.label}>
                  {name(l.from)} → {name(l.to)}: {l.label}
                </li>
              ))}
            </ul>
          )
        );
      })()}
    </section>
  );
}
