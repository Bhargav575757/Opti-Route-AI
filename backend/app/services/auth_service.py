import secrets
from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import hash_password, verify_password, create_access_token

class AuthService:
    def hash_password(self, password: str) -> str:
        return hash_password(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return verify_password(plain_password, hashed_password)

    def create_user(self, db: Session, user_in: UserRegister) -> User:
        hashed_pw = self.hash_password(user_in.password)
        api_key = f"op_key_{secrets.token_hex(16)}"
        # Public registration always creates a standard 'user' account; ignore any requested role.
        role = "user"
        user = User(
            email=str(user_in.email).lower().strip(),
            hashed_password=hashed_pw,
            full_name=user_in.full_name.strip(),
            role=role,
            plan_tier="free",
            is_active=True,
            api_key=api_key
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def authenticate_user(self, db: Session, login_in: UserLogin) -> Optional[User]:
        user = db.query(User).filter(User.email == str(login_in.email).lower().strip()).first()
        if not user:
            return None
        if not self.verify_password(login_in.password, user.hashed_password):
            return None
        return user

    def generate_token(self, user: User) -> str:
        claims = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "plan_tier": user.plan_tier
        }
        return create_access_token(claims)

auth_service = AuthService()
