
import re
from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100, description="Password must be at least 8 characters")
    confirm_password: Optional[str] = Field(None, description="Must match password when provided")
    full_name: str = Field(..., min_length=1, max_length=255)
    role: Optional[str] = "user"

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("Name must be at least 2 characters long")
        if len(v) > 100:
            raise ValueError("Name must not exceed 100 characters")
        # Only letters, spaces, hyphens, apostrophes allowed (like Google)
        if not re.match(r"^[a-zA-Z\s'\-]+$", v):
            raise ValueError("Name can only contain letters, spaces, hyphens, and apostrophes")
        # Must contain at least one letter
        if not any(c.isalpha() for c in v):
            raise ValueError("Name must contain at least one letter")
        return v

    @field_validator("email")
    @classmethod
    def validate_email_strict(cls, v: str) -> str:
        v = v.lower().strip()
        # Reject disposable/temporary email domains (like Google does)
        disposable_domains = [
            "tempmail.com", "throwaway.email", "guerrillamail.com",
            "mailinator.com", "yopmail.com", "10minutemail.com",
            "trashmail.com", "fakeinbox.com", "sharklasers.com",
            "guerrillamailblock.com", "grr.la", "dispostable.com",
            "maildrop.cc", "temp-mail.org"
        ]
        domain = v.split("@")[-1]
        if domain in disposable_domains:
            raise ValueError("Please use a valid, non-disposable email address")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        errors = []
        if len(v) < 8:
            errors.append("at least 8 characters")
        if not re.search(r"[A-Z]", v):
            errors.append("at least one uppercase letter")
        if not re.search(r"[a-z]", v):
            errors.append("at least one lowercase letter")
        if not re.search(r"\d", v):
            errors.append("at least one number")
        if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?~`]", v):
            errors.append("at least one special character (!@#$%^&*...)")
        if errors:
            raise ValueError("Password must contain: " + ", ".join(errors))
        # Check for common weak passwords
        common_passwords = [
            "password", "12345678", "qwerty123", "abc12345",
            "password1", "iloveyou", "admin123", "welcome1",
            "letmein12", "monkey123"
        ]
        if v.lower() in common_passwords:
            raise ValueError("This password is too common. Please choose a stronger password")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_must_match(cls, v: Optional[str], info) -> Optional[str]:
        if v is None:
            return v
        password = info.data.get("password")
        if password and v != password:
            raise ValueError("Passwords do not match")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserProfileResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    plan_tier: str
    is_active: Optional[bool] = True
    api_key: Optional[str] = None
    theme_preference: Optional[str] = "dark"
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserPreferencesUpdate(BaseModel):
    theme_preference: str

    @field_validator("theme_preference")
    @classmethod
    def validate_theme(cls, v: str) -> str:
        val = (v or "").strip().lower()
        if val not in ("light", "dark", "system"):
            raise ValueError("theme_preference must be 'light', 'dark', or 'system'")
        return val

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfileResponse
