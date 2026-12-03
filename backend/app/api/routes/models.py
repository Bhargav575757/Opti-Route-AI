from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.llm_model import LLMModel
from app.api.dependencies import get_current_admin_user

router = APIRouter()

DEFAULT_MODELS = [
    {
        "name": "mock-fast",
        "display_name": "Mock Fast Engine",
        "provider": "mock",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0001,
        "cost_per_1k_output": 0.0002,
        "avg_latency_ms": 150.0,
        "capability_score": 72.0,
        "is_active": True
    },
    {
        "name": "mock-balanced",
        "display_name": "Mock Balanced Engine",
        "provider": "mock",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0005,
        "cost_per_1k_output": 0.0010,
        "avg_latency_ms": 350.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "mock-advanced",
        "display_name": "Mock Advanced Flagship",
        "provider": "mock",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0020,
        "cost_per_1k_output": 0.0060,
        "avg_latency_ms": 600.0,
        "capability_score": 96.0,
        "is_active": True
    },
    {
        "name": "gpt-3.5-turbo",
        "display_name": "OpenAI GPT-3.5 Turbo",
        "provider": "openai",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0015,
        "cost_per_1k_output": 0.0020,
        "avg_latency_ms": 350.0,
        "capability_score": 75.0,
        "is_active": True
    },
    {
        "name": "gpt-4o-mini",
        "display_name": "OpenAI GPT-4o Mini",
        "provider": "openai",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.00015,
        "cost_per_1k_output": 0.0006,
        "avg_latency_ms": 450.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "gpt-4o",
        "display_name": "OpenAI GPT-4o Flagship",
        "provider": "openai",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0050,
        "cost_per_1k_output": 0.0150,
        "avg_latency_ms": 900.0,
        "capability_score": 98.0,
        "is_active": True
    },
    {
        "name": "openai/gpt-oss-20b",
        "display_name": "Groq/Grok Fast OSS 20B",
        "provider": "groq",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0001,
        "cost_per_1k_output": 0.0002,
        "avg_latency_ms": 220.0,
        "capability_score": 78.0,
        "is_active": True
    },
    {
        "name": "qwen/qwen3.8-27b",
        "display_name": "Groq/Grok Qwen 27B",
        "provider": "groq",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0002,
        "cost_per_1k_output": 0.0005,
        "avg_latency_ms": 400.0,
        "capability_score": 89.0,
        "is_active": True
    },
    {
        "name": "openai/gpt-oss-120b",
        "display_name": "Groq/Grok Flagship OSS 120B",
        "provider": "groq",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0005,
        "cost_per_1k_output": 0.0015,
        "avg_latency_ms": 750.0,
        "capability_score": 97.0,
        "is_active": True
    },
    {
        "name": "llama3:8b",
        "display_name": "Ollama Llama 3 8B (Local)",
        "provider": "ollama",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0000,
        "cost_per_1k_output": 0.0000,
        "avg_latency_ms": 650.0,
        "capability_score": 85.0,
        "is_active": True
    },
    # OpenRouter Free Models
    {
        "name": "liquid/lfm-3-1.7b:free",
        "display_name": "OpenRouter Liquid LFM 1.7B (Free)",
        "provider": "openrouter",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 740.0,
        "capability_score": 76.0,
        "is_active": True
    },
    {
        "name": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "OpenRouter Nemotron 3.5 Lightning (Free)",
        "provider": "openrouter",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 940.0,
        "capability_score": 80.0,
        "is_active": True
    },
    {
        "name": "google/gemma-4-26b-a4b-it:free",
        "display_name": "OpenRouter Gemma 4 26B (Free)",
        "provider": "openrouter",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1800.0,
        "capability_score": 89.0,
        "is_active": True
    },
    {
        "name": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "OpenRouter Nemotron 3 Ultra 550B (Free)",
        "provider": "openrouter",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2200.0,
        "capability_score": 96.0,
        "is_active": True
    },
    # Google Gemini
    {
        "name": "gemma-4-26b-a4b-it",
        "display_name": "Google Gemini Gemma 4 26B",
        "provider": "gemini",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1500.0,
        "capability_score": 90.0,
        "is_active": True
    },
    # Cloudflare Workers AI
    {
        "name": "@cf/openai/gpt-oss-20b",
        "display_name": "Cloudflare Workers AI GPT-OSS 20B",
        "provider": "cloudflare",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1900.0,
        "capability_score": 78.0,
        "is_active": True
    },
    {
        "name": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "display_name": "Cloudflare Workers AI Mistral Small 24B",
        "provider": "cloudflare",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2200.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        "display_name": "Cloudflare Workers AI Llama 3.3 70B",
        "provider": "cloudflare",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2500.0,
        "capability_score": 93.0,
        "is_active": True
    }
]

@router.get("/models")
async def get_models(db: Session = Depends(get_db)):
    models = db.query(LLMModel).all()
    existing_names = {m.name for m in models}
    
    # Ensure any new default models get seeded
    new_added = False
    for item in DEFAULT_MODELS:
        if item["name"] not in existing_names:
            db.add(LLMModel(**item))
            new_added = True
    if new_added:
        db.commit()
        models = db.query(LLMModel).all()
        
    return models

@router.get("/models/{model_id}")
async def get_model(model_id: int, db: Session = Depends(get_db)):
    model = db.query(LLMModel).filter(LLMModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found.")
    return model

@router.patch("/models/{model_id}")
async def toggle_model_active(
    model_id: int, 
    is_active: bool, 
    db: Session = Depends(get_db),
    admin_user = Depends(get_current_admin_user)
):
    model = db.query(LLMModel).filter(LLMModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found.")
    model.is_active = is_active
    db.commit()
    db.refresh(model)
    return model
