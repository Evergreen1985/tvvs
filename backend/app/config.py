from pydantic_settings import BaseSettings
from pathlib import Path
import logging

BASE_DIR = Path(__file__).resolve().parent.parent
logger = logging.getLogger(__name__)

_INSECURE_KEYS = {
    "tvvs-phase1-secret-key-2026",
    "changeme-in-production-use-long-random-string",
}


class Settings(BaseSettings):
    APP_NAME: str = "Traffic Vehicle Validation System"
    VERSION: str = "1.1.0"
    DEBUG: bool = False

    ENVIRONMENT: str = "production"

    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/tvvs.db"

    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_FILE_SIZE_MB: int = 50

    AUTO_APPROVE_THRESHOLD: float = 0.95
    SOFT_FLAG_THRESHOLD: float = 0.80
    HUMAN_QUEUE_THRESHOLD: float = 0.60

    PILOT_COUNTRIES: list[str] = ["USA", "UK", "DEU", "IND", "UAE", "AUS"]

    SECRET_KEY: str = "tvvs-phase1-secret-key-2026"
    ALGORITHM: str = "HS256"

    DEDUP_WINDOW_HOURS: int = 24

    ANTHROPIC_API_KEY: str = ""
    ENABLE_LLM_REASONING: bool = True

    DVLA_API_KEY: str = ""

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_NAME: str = "TVVS Outreach"
    SMTP_FROM_EMAIL: str = ""

    REDIS_URL: str = ""

    QUEUE_WORKERS: int = 4

    # Restrict to your domain in production (e.g. https://tvvs.yourdomain.com)
    CORS_ORIGINS: str = "http://localhost"

    # Set to false in production to disable demo seed data
    SEED_DEMO_DATA: bool = True

    # Google OAuth2 — Sign in with Google (founder login)
    GOOGLE_OAUTH_CLIENT_ID: str = "476964076039-oe4knkdh5qkd0oeubl10a653m5k5qcfd.apps.googleusercontent.com"

    # Google Calendar / Meet integration
    GOOGLE_CREDENTIALS_FILE: str = ""   # path to service account JSON or OAuth2 credentials.json
    GOOGLE_TOKEN_FILE: str = ""         # path to OAuth2 token.json (auto-created after first auth)
    GOOGLE_USE_SERVICE_ACCOUNT: bool = True
    DEMO_ORGANIZER_EMAIL: str = ""      # e.g. gowrisainath@intelliverify.ai
    DEMO_ORGANIZER_NAME: str = "TVVS Demo Team"
    DEMO_DURATION_MINUTES: int = 60

    class Config:
        env_file = ".env"

    def validate_production(self) -> None:
        """Call at startup — raises on insecure production config."""
        if self.ENVIRONMENT != "production":
            return
        if self.SECRET_KEY in _INSECURE_KEYS:
            raise RuntimeError(
                "\n\n[TVVS] SECURITY ERROR: SECRET_KEY is still the default insecure value.\n"
                "Generate a secure key and set it in your .env file:\n"
                "  python -c \"import secrets; print(secrets.token_hex(32))\"\n"
                "Then set SECRET_KEY=<generated_value> in your .env file.\n"
            )
        if self.CORS_ORIGINS in ("*", "http://localhost") :
            logger.warning(
                "[TVVS] CORS_ORIGINS is '%s' — set it to your production domain "
                "(e.g. CORS_ORIGINS=https://tvvs.yourdomain.com)", self.CORS_ORIGINS
            )


settings = Settings()
