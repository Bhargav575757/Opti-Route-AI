from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.subscription import SubscriptionPlan, UpgradePlanRequest
from app.models.user import User
from app.api.dependencies import get_current_user

router = APIRouter()

PLANS = [
    SubscriptionPlan(
        id="free",
        name="Developer Free Tier",
        price_usd=0.00,
        price_inr=0.00,
        billing_period="month",
        features=[
            "Up to 1,000 requests / month",
            "Basic complexity classification",
            "Mock & Low-cost model access",
            "Standard Redis caching",
            "Community Support"
        ],
        request_limit="1,000 requests/mo",
        max_escalations=1,
        is_popular=False
    ),
    SubscriptionPlan(
        id="pro",
        name="Pro Router Plan",
        price_usd=29.00,
        price_inr=2420.00,
        billing_period="month",
        features=[
            "Up to 50,000 requests / month",
            "Advanced NLP feature analysis",
            "Full Multi-LLM provider access (GPT-4o, Groq/Grok Flagship OSS)",
            "Automated post-generation quality verification",
            "Auto-escalation failsafe triggers",
            "Comprehensive INR (₹) telemetry & financial analytics",
            "Priority Email Support"
        ],
        request_limit="50,000 requests/mo",
        max_escalations=2,
        is_popular=True
    ),
    SubscriptionPlan(
        id="enterprise",
        name="Enterprise SaaS Plan",
        price_usd=199.00,
        price_inr=16600.00,
        billing_period="month",
        features=[
            "Unlimited monthly requests",
            "Custom fine-tuned complexity classifiers",
            "Dedicated Redis cache cluster integration",
            "Custom routing rules & SLA latency targets",
            "Custom API Key configuration",
            "24/7 Dedicated Support & SLA guarantee"
        ],
        request_limit="Unlimited",
        max_escalations=3,
        is_popular=False
    )
]

@router.get("/subscription/plans", response_model=List[SubscriptionPlan])
async def get_plans():
    return PLANS

@router.post("/subscription/upgrade")
async def upgrade_subscription(
    payload: UpgradePlanRequest, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    valid_tiers = ["free", "pro", "enterprise"]
    if payload.plan_tier.lower() not in valid_tiers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Invalid plan tier specified. Must be one of: {', '.join(valid_tiers)}"
        )
    
    current_user.plan_tier = payload.plan_tier.lower()
    db.commit()
    db.refresh(current_user)
    
    return {
        "status": "success",
        "message": f"Successfully upgraded subscription for {current_user.email} to '{payload.plan_tier.upper()}' plan!",
        "user_id": current_user.id,
        "email": current_user.email,
        "plan_tier": current_user.plan_tier
    }
