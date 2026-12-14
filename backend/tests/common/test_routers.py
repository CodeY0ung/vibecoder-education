from main import app, find_routers


def test_every_bc_router_is_registered():
    """main.py를 고치지 않아도 모든 기능의 router가 등록된다."""
    tags = {tag for router in find_routers() for tag in router.tags}
    assert {"projects", "accounts", "analysis", "interview", "rag", "admin"} <= tags
    paths = set(app.openapi()["paths"])
    assert {"/api/projects", "/api/analyses", "/api/ask", "/api/interview/evaluate", "/api/me"} <= paths

