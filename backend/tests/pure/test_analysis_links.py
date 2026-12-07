"""화면의 호출과 서버의 라우트를 코드만으로 잇는다."""
from threading import Event

from apps.analysis.adapter.outbound.tree_sitter_parser import TreeSitterParser
from apps.analysis.app.outline_builder import OutlineBuilder
from apps.analysis.domain import candidates as snippets
from apps.analysis.domain.links import CALL, HTTP, find_links

SOURCES = {
    "web/client.ts": """export class Users {
  static remove(id: string) {
    return client.delete({ url: '/api/v1/users/{id}' })
  }
}
export class Items {
  static remove(id: string) {
    return client.delete({ url: '/api/v1/items/{id}' })
  }
}
""",
    "web/page.tsx": """import { Items } from "./client"

export function onDelete(id: string) {
  const done = true
  return Items.remove(id)
}

export async function load() {
  const url = "/api/v1/items/"
  return fetch("/api/v1/items/")
}
""",
    "server/items.py": """from fastapi import APIRouter

from server.store import erase

router = APIRouter(prefix="/items")


@router.get("/")
def read_items():
    rows = []
    rows.sort()
    return rows


@router.delete("/{id}")
def delete_item(id: str):
    erase(id)
    done = True
    return done
""",
    "server/users.py": """from fastapi import APIRouter

router = APIRouter(prefix="/users")


@router.delete("/{id}")
def delete_user(id: str):
    first = id
    second = first
    return second
""",
    "server/store.py": """def erase(id):
    first = id
    second = first
    return second
""",
}


def test_screen_calls_reach_the_matching_route_and_function(tmp_path):
    for name, text in SOURCES.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    outline = OutlineBuilder(TreeSitterParser()).build(tmp_path, tuple(sorted(SOURCES)), Event())
    found = snippets.with_handlers(outline, snippets.build_candidates(outline, SOURCES))
    names = {c.id: c.name for c in found}
    links = {(names[l.source], names[l.target], l.kind) for l in find_links(outline, SOURCES, found)}

    # 같은 이름 remove가 두 클래스에 있어도 부른 클래스의 주소로만 잇는다
    assert ("onDelete", "delete_item", HTTP) in links
    assert ("onDelete", "delete_user", HTTP) not in links
    assert ("load", "read_items", HTTP) in links
    assert ("delete_item", "erase", CALL) in links
