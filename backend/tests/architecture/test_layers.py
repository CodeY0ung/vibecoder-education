"""의존 방향과 BC 분리 검사. 규칙은 backend/CLAUDE.md 참고."""
import ast
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]


def imported(tree: ast.AST, package: list[str]):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            prefix = base + (node.module.split(".") if node.module else [])
            for alias in node.names:
                yield ".".join(prefix + [alias.name])


def allowed(parts: tuple[str, ...], module: str) -> bool:
    """parts: backend 기준 파일 경로 조각. module: import한 이름."""
    target = module.split(".")
    if parts[0] == "core":
        return target[0] != "apps"
    bc, rest = parts[1], parts[2:]
    if len(rest) == 1:  # BC 바로 아래의 __init__.py
        return target[0] in sys.stdlib_module_names
    layer = rest[0] if rest[0] != "adapter" else (rest[1] if len(rest) > 2 else "adapter")
    if target[0] == "apps":
        if len(target) < 3 or target[1] != bc:
            return False  # 다른 BC는 import하지 않는다
        to = target[2] if target[2] != "adapter" else (target[3] if len(target) > 3 else "adapter")
        return to in {
            "domain": {"domain"},
            "app": {"domain", "app"},
            "inbound": {"domain", "app", "inbound", "dependencies"},
            "outbound": {"domain", "app", "outbound"},
            "dependencies": {"domain", "app", "outbound", "dependencies"},
        }.get(layer, set())
    standard = target[0] in sys.stdlib_module_names
    if layer == "domain":
        return standard
    if layer == "app":
        return standard or target[0] == "pydantic"
    if layer == "outbound":
        return target[0] not in {"fastapi", "starlette"}
    if layer in {"inbound", "dependencies"}:
        return True
    return standard


def find_violations(root: Path) -> list[str]:
    found = []
    for top in ("core", "apps"):
        for path in sorted((root / top).rglob("*.py")):
            parts = path.relative_to(root).parts
            if parts == ("apps", "__init__.py"):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            for module in imported(tree, list(parts[:-1])):
                if not allowed(parts, module):
                    found.append(f"{'/'.join(parts)} -> {module}")
    return found


def test_layers_follow_dependency_rules():
    assert find_violations(BACKEND) == []


def test_checker_detects_violations(tmp_path):
    bad = {
        "apps/a/domain/x.py": "import fastapi",
        "apps/a/app/x.py": "from apps.a.adapter.outbound import repo",
        "apps/a/adapter/inbound/x.py": "from apps.a.adapter.outbound import repo",
        "apps/a/adapter/outbound/x.py": "import fastapi",
        "apps/a/dependencies/x.py": "from apps.b.app import thing",
        "apps/a/app/y.py": "from ...b import thing",
        "core/x.py": "from apps.a.domain import thing",
    }
    (tmp_path / "core").mkdir()
    for name, source in bad.items():
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(source, encoding="utf-8")
    assert {v.split(" -> ")[0] for v in find_violations(tmp_path)} == set(bad)
