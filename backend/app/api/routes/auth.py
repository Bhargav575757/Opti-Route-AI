from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.auth import UserRegister, UserLogin, UserProfileResponse, TokenResponse, UserPreferencesUpdate
from app.services.auth_service import auth_service
from app.models.user import User
from app.api.dependencies import get_current_user
from app.core.rate_limiter import create_rate_limit_dependency

router = APIRouter()

auth_rate_limit = create_rate_limit_dependency(requests_limit=20, window_seconds=60)

@router.post(
    "/auth/register", 
    response_model=TokenResponse, 
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limit)]
)
async def register(payload: UserRegister, db: Session = Depends(get_db)):
    email_clean = str(payload.email).lower().strip()
    existing = db.query(User).filter(User.email == email_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="A user with this email address already exists."
        )
    
    user = auth_service.create_user(db, payload)
    token = auth_service.generate_token(user)
    return TokenResponse(
        access_token=token, 
        user=UserProfileResponse.model_validate(user)
    )

@router.post(
    "/auth/login", 
    response_model=TokenResponse,
    dependencies=[Depends(auth_rate_limit)]
)
async def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = auth_service.authenticate_user(db, payload)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid email or password."
        )
    if hasattr(user, "is_active") and not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated."
        )
        
    token = auth_service.generate_token(user)
    return TokenResponse(
        access_token=token, 
        user=UserProfileResponse.model_validate(user)
    )

@router.get("/auth/me", response_model=UserProfileResponse)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    """
    Returns the authenticated user's profile.
    Requires a valid signed JWT Bearer token.
    Insecure demo-admin fallbacks have been permanently removed.
    """
    return current_user


@router.put("/auth/preferences", response_model=UserProfileResponse)
async def update_my_preferences(
    payload: UserPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Persist the authenticated user's UI preferences (e.g., theme_preference)."""
    current_user.theme_preference = payload.theme_preference
    db.commit()
    db.refresh(current_user)
    return current_user
