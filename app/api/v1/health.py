from fastapi import APIRouter

router = APIRouter()

# Day 1 (task 1.8): extend to report database readiness
@router.get("/health")
async def health():
    return {"status": "ok"}