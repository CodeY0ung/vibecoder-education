from importlib import import_module
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import get_settings

APPS = Path(__file__).resolve().parent / "apps"


def find_routers() -> list[APIRouter]:
    """apps/<BC>/adapter/inbound/api.py의 router를 모두 찾는다. 이름이 _로 시작하는 폴더(_template)는 뺀다.

    기능을 더하거나 빼도 이 파일은 고치지 않는다.
    """
    found = []
    for api in sorted(APPS.glob("*/adapter/inbound/api.py")):
        bc = api.parts[-4]
        if not bc.startswith("_"):
            found.append(import_module(f"apps.{bc}.adapter.inbound.api").router)
    return found


settings = get_settings()
app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_base_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
for router in find_routers():
    app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
