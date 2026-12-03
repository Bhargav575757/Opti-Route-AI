import os
from typing import Optional, List
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_FALLBACK_SECRET = "optiroute_secret_key_change_me_super_secure_2026"
_KNOWN_WEAK_SECRETS = {
    "",
    _DEV_FALLBACK_SECRET,
    "optiroute_secret_key_change_me",
    "secret",
    "changeme",
}

# Resolve the project root .env file so FastAPI loads the same .env
# regardless of whether uvicorn is started from root or backend/
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT_ENV_PATH = os.path.join(ROOT_DIR, ".env")
FALLBACK_ENV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
ENV_FILE_PATH = ROOT_ENV_PATH if os.path.exists(ROOT_ENV_PATH) else FALLBACK_ENV_PATH


def _parse_openrouter_models_from_env(env_path: str) -> List[str]:
    """
    Reads all OPENROUTER_MODEL_* lines from .env in order,
    preserving entries even if a key name is repeated.
    """
    models: List[str] = []
    if not os.path.exists(env_path):
        return models
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k.startswith("OPENROUTER_MODEL_") and v and v not in models:
                    models.append(v)
    except Exception:
        pass
    return models


class Settings(BaseSettings):
    PROJECT_NAME: str = "OptiRoute AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./optiroute.db"
    DATABASE_PATH: Optional[str] = None

    # Environment & CORS
    ENVIRONMENT: str = "development"  # development, staging, production
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"

    # Security & Authentication
    SECRET_KEY: str = _DEV_FALLBACK_SECRET
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Redis Cache
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_ENABLED: bool = True
    DEFAULT_CACHE_TTL: int = 3600  # seconds

    # Provider API Keys
    GROQ_API_KEY: Optional[str] = None
    GROK_API_KEY: Optional[str] = None
    XAI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # OpenRouter
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODEL_1: Optional[str] = None
    OPENROUTER_MODEL_2: Optional[str] = None
    OPENROUTER_MODEL_3: Optional[str] = None
    OPENROUTER_MODEL_4: Optional[str] = None

    # Google Gemini
    GEMINI_API_KEY: Optional[str] = None

    # Cloudflare Workers AI
    CLOUDFLARE_API_TOKEN: Optional[str] = None
    CLOUDFLARE_ACCOUNT_ID: Optional[str] = None
    CLOUDFLARE_MODEL_1: Optional[str] = None
    CLOUDFLARE_MODEL_2: Optional[str] = None
    CLOUDFLARE_MODEL_3: Optional[str] = None

    # Cohere
    COHERE_API_KEY: Optional[str] = None

    # Provider Execution Controls
    PROVIDER_TIMEOUT_SECONDS: float = 10.0
    PROVIDER_TIMEOUT_SIMPLE: float = 10.0
    PROVIDER_TIMEOUT_MODERATE: float = 20.0
    PROVIDER_TIMEOUT_COMPLEX: float = 35.0
    REQUEST_DEADLINE_SECONDS: float = 40.0
    REQUEST_DEADLINE_SIMPLE: float = 15.0
    REQUEST_DEADLINE_MODERATE: float = 40.0
    REQUEST_DEADLINE_COMPLEX: float = 65.0
    PROVIDER_MAX_RETRIES: int = 0
    CIRCUIT_BREAKER_COOLDOWN_SECONDS: int = 60
    CIRCUIT_BREAKER_FAILURE_THRESHOLD: int = 2
    ALLOW_MOCK_FALLBACK: bool = False
    FREE_ONLY_MODE: bool = False

    # Routing & Escalation Controls
    QUALITY_THRESHOLD: float = 75.0  # Out of 100
    MAX_ESCALATIONS: int = 1
    ROUTING_STRATEGY: str = "cost_optimized"  # cost_optimized, performance_first, balanced

    # Currency & Paid Benchmark Pricing Configuration
    DEFAULT_CURRENCY: str = "INR"
    USD_TO_INR_RATE: float = 92.97
    EXCHANGE_RATE_UPDATED_AT: str = "2026-12-02"
    BENCHMARK_PRICING_VERSION: str = "2026-12-02"

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 120

    # ML Classifier Model Path
    MODEL_PATH: str = "app/ml/model/complexity_model.pkl"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @model_validator(mode="after")
    def validate_production_security(self):
        env_norm = (self.ENVIRONMENT or "development").strip().lower()
        if env_norm in ("production", "prod"):
            key_clean = (self.SECRET_KEY or "").strip()
            if key_clean in _KNOWN_WEAK_SECRETS or len(key_clean) < 32:
                raise ValueError(
                    "In production, SECRET_KEY must be explicitly set via environment variable "
                    "to a strong random string of at least 32 characters."
                )
            if "*" in self.allowed_origins_list:
                raise ValueError("Wildcard '*' in ALLOWED_ORIGINS is not permitted in production.")
        return self

    @property
    def allowed_origins_list(self) -> List[str]:
        origins = [o.strip() for o in (self.ALLOWED_ORIGINS or "").split(",") if o.strip()]
        return origins or ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def resolved_database_url(self) -> str:
        # 1. Explicit DATABASE_PATH always takes precedence (no silent fallback)
        if self.DATABASE_PATH and self.DATABASE_PATH.strip():
            abs_path = os.path.abspath(self.DATABASE_PATH.strip())
            return f"sqlite:///{abs_path}"

        # 2. Custom non-default DATABASE_URL (e.g., PostgreSQL or explicit SQLite URL)
        raw_url = (self.DATABASE_URL or "").strip()
        if raw_url and raw_url not in ("sqlite:///./optiroute.db", "sqlite:///optiroute.db"):
            return raw_url

        # 3. Render Free / production without Persistent Disk -> writable /tmp/optiroute/optiroute.db
        is_render = os.getenv("RENDER", "").strip().lower() in ("true", "1", "yes")
        is_prod = (self.ENVIRONMENT or "development").strip().lower() in ("production", "prod")
        if is_render or is_prod:
            return "sqlite:////tmp/optiroute/optiroute.db"

        # 4. Local development default -> backend/optiroute.db
        return f"sqlite:///{os.path.join(BACKEND_DIR, 'optiroute.db')}"

    @property
    def xai_api_key(self) -> Optional[str]:
        return self.XAI_API_KEY or self.GROK_API_KEY

    @property
    def openrouter_models(self) -> List[str]:
        parsed = _parse_openrouter_models_from_env(ENV_FILE_PATH)
        if parsed:
            return parsed
        return [
            m for m in [
                self.OPENROUTER_MODEL_1,
                self.OPENROUTER_MODEL_2,
                self.OPENROUTER_MODEL_3,
                self.OPENROUTER_MODEL_4,
            ] if m
        ]

    @property
    def cloudflare_models(self) -> List[str]:
        return [
            m for m in [
                self.CLOUDFLARE_MODEL_1,
                self.CLOUDFLARE_MODEL_2,
                self.CLOUDFLARE_MODEL_3,
            ] if m
        ]

    def get_provider_timeout(self, complexity: str) -> float:
        tier = (complexity or "").upper()
        if tier == "SIMPLE":
            return self.PROVIDER_TIMEOUT_SIMPLE
        if tier == "MODERATE":
            return self.PROVIDER_TIMEOUT_MODERATE
        if tier == "COMPLEX":
            return self.PROVIDER_TIMEOUT_COMPLEX
        return self.PROVIDER_TIMEOUT_SECONDS

    def get_request_deadline(self, complexity: str) -> float:
        tier = (complexity or "").upper()
        if tier == "SIMPLE":
            return self.REQUEST_DEADLINE_SIMPLE
        if tier == "MODERATE":
            return self.REQUEST_DEADLINE_MODERATE
        if tier == "COMPLEX":
            return self.REQUEST_DEADLINE_COMPLEX
        return self.REQUEST_DEADLINE_SECONDS


settings = Settings()
