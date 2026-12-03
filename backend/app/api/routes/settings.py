from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.schemas.settings import SystemSettingsSchema, SystemSettingsUpdate
from app.core.config import settings
from app.core.database import get_db
from app.models.system_setting import SystemSetting
from app.api.dependencies import get_current_admin_user

router = APIRouter()

def _get_setting_val(db: Session, key: str, default: any):
    try:
        row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if row and row.value is not None:
            return row.value
    except Exception:
        pass
    return default

def _set_setting_val(db: Session, key: str, value: str, description: str = ""):
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if row:
        row.value = value
        if description:
            row.description = description
    else:
        row = SystemSetting(key=key, value=value, description=description)
        db.add(row)
    db.commit()

@router.get("/settings", response_model=SystemSettingsSchema)
async def get_settings(db: Session = Depends(get_db)):
    q_thresh = float(_get_setting_val(db, "quality_threshold", settings.QUALITY_THRESHOLD))
    cache_en = str(_get_setting_val(db, "cache_enabled", str(settings.CACHE_ENABLED))).lower() in ["true", "1"]
    cache_ttl = int(_get_setting_val(db, "cache_ttl_seconds", settings.DEFAULT_CACHE_TTL))
    max_esc = int(_get_setting_val(db, "max_escalations", settings.MAX_ESCALATIONS))
    strat = str(_get_setting_val(db, "routing_strategy", settings.ROUTING_STRATEGY))

    return SystemSettingsSchema(
        quality_threshold=q_thresh,
        cache_enabled=cache_en,
        cache_ttl_seconds=cache_ttl,
        max_escalations=max_esc,
        routing_strategy=strat,
        openai_key_configured=bool(settings.OPENAI_API_KEY),
        groq_key_configured=bool(settings.GROQ_API_KEY or settings.GROK_API_KEY),
        grok_key_configured=bool(settings.GROQ_API_KEY or settings.GROK_API_KEY),
        ollama_available=True
    )

@router.put("/settings", response_model=SystemSettingsSchema)
async def update_settings(
    payload: SystemSettingsUpdate, 
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_admin_user)
):
    if payload.quality_threshold is not None:
        settings.QUALITY_THRESHOLD = payload.quality_threshold
        _set_setting_val(db, "quality_threshold", str(payload.quality_threshold), "Quality score threshold")
    if payload.cache_enabled is not None:
        settings.CACHE_ENABLED = payload.cache_enabled
        _set_setting_val(db, "cache_enabled", str(payload.cache_enabled), "Cache enabled switch")
    if payload.cache_ttl_seconds is not None:
        settings.DEFAULT_CACHE_TTL = payload.cache_ttl_seconds
        _set_setting_val(db, "cache_ttl_seconds", str(payload.cache_ttl_seconds), "Default cache TTL in seconds")
    if payload.max_escalations is not None:
        settings.MAX_ESCALATIONS = payload.max_escalations
        _set_setting_val(db, "max_escalations", str(payload.max_escalations), "Max escalation attempts")
    if payload.routing_strategy is not None:
        settings.ROUTING_STRATEGY = payload.routing_strategy
        _set_setting_val(db, "routing_strategy", str(payload.routing_strategy), "Active routing strategy")

    return await get_settings(db)
