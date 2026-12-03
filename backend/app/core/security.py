import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
import bcrypt
from app.core.config import settings

logger = logging.getLogger("optiroute.security")

# Initialize Argon2 Password Hasher
ph = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16
)

def hash_password(password: str) -> str:
    """
    Hashes password using Argon2id.
    """
    try:
        return ph.hash(password)
    except Exception as e:
        logger.warning(f"Argon2 hashing error: {e}. Falling back to bcrypt.")
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies plain password against hashed password.
    Supports Argon2, bcrypt, and legacy PBKDF2 hashes for backwards compatibility.
    """
    if not hashed_password or not plain_password:
        return False

    # 1. Try Argon2
    if hashed_password.startswith("$argon2"):
        try:
            return ph.verify(hashed_password, plain_password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
        except Exception as e:
            logger.error(f"Error verifying Argon2 hash: {e}")
            return False

    # 2. Try Bcrypt
    if hashed_password.startswith("$2a$") or hashed_password.startswith("$2b$") or hashed_password.startswith("$2y$"):
        try:
            return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except Exception:
            return False

    # 3. Legacy PBKDF2 SHA256 check (for pre-existing seed records)
    try:
        legacy_salt = "optiroute_salt_2026"
        legacy_hash = hashlib.pbkdf2_hmac(
            'sha256',
            plain_password.encode('utf-8'),
            legacy_salt.encode('utf-8'),
            100000
        ).hex()
        if legacy_hash == hashed_password:
            return True
    except Exception:
        pass

    return False

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Creates signed and expiring JWT access token.
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "iat": now,
        "exp": expire,
        "iss": "optiroute-ai"
    })
    
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decodes and validates signed JWT token.
    Returns payload if valid, None if invalid or expired.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            issuer="optiroute-ai"
        )
        return payload
    except jwt.ExpiredSignatureError:
        logger.info("Token signature has expired.")
        return None
    except jwt.PyJWTError as e:
        logger.info(f"Invalid JWT token: {e}")
        return None

