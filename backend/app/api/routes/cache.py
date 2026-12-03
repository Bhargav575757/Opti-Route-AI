from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.cache_service import cache_service
from app.models.cache_entry import CacheEntry
from app.api.dependencies import get_current_admin_user

router = APIRouter()

@router.get("/cache/stats")
async def get_cache_stats():
    return await cache_service.get_stats()

@router.get("/cache")
async def get_cache_entries(limit: int = 100, db: Session = Depends(get_db)):
    entries = db.query(CacheEntry).order_by(CacheEntry.last_accessed_at.desc()).limit(limit).all()
    return entries

@router.delete("/cache/clear")
async def clear_cache(
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_admin_user)
):
    await cache_service.clear_cache(db=db)
    return {"status": "success", "message": "Scoped OptiRoute cache memory cleared successfully."}

@router.delete("/cache/{key}")
async def delete_cache_entry(
    key: str, 
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_admin_user)
):
    success = await cache_service.delete_entry(key, db=db)
    if not success:
        return {"status": "success", "message": f"Cache key '{key}' was not found or already evicted."}
    return {"status": "success", "message": f"Cache key '{key}' evicted."}
