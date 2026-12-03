import os
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.database import get_db
from app.core.redis import cache_manager
from app.core.config import settings
from app.services.llm_service import llm_execution_service

router = APIRouter()

@router.get("/health")
async def health_check(db: Session = Depends(get_db)):
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    redis_stats = await cache_manager.get_stats()
    ml_model_status = "loaded" if os.path.exists(settings.MODEL_PATH) else "fallback_mode"
    provider_health = await llm_execution_service.check_all_providers()

    key_flags = {
        "groq": bool(settings.GROQ_API_KEY),
        "grok": bool(settings.xai_api_key),
        "openrouter": bool(settings.OPENROUTER_API_KEY),
        "gemini": bool(settings.GEMINI_API_KEY),
        "cloudflare": bool(settings.CLOUDFLARE_API_TOKEN and settings.CLOUDFLARE_ACCOUNT_ID),
        "openai": bool(settings.OPENAI_API_KEY),
        "ollama": bool(settings.OLLAMA_BASE_URL),
        "mock": True,
    }

    safe_providers = {}
    for pname, pinfo in (provider_health or {}).items():
        cleaned = {k: v for k, v in pinfo.items() if k != "configured_key"}
        cleaned["key_configured"] = key_flags.get(pname, False)
        safe_providers[pname] = cleaned

    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": db_status,
        "cache": redis_stats,
        "ml_classifier": ml_model_status,
        "routing_strategy": settings.ROUTING_STRATEGY,
        "providers": safe_providers,
        "openai_key_configured": key_flags["openai"],
        "groq_key_configured": key_flags["groq"],
        "grok_key_configured": key_flags["grok"],
        "openrouter_key_configured": key_flags["openrouter"],
        "gemini_key_configured": key_flags["gemini"],
        "cloudflare_key_configured": key_flags["cloudflare"],
        "free_only_mode": settings.FREE_ONLY_MODE
    }
