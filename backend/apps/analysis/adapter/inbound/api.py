from fastapi import APIRouter

# 형식은 docs/specs/api.md
router = APIRouter(prefix="/api/analyses", tags=["analysis"])
