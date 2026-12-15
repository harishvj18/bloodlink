from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./bloodlink.db"
    DATABASE_SSL: bool = False
    SEED_ON_START: bool = False
    SECRET_KEY: str = "bloodlink-dev-secret-change-before-any-real-deployment"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 10
    REGISTER_RATE_LIMIT_PER_MINUTE: int = 10
    ACCOUNT_LOCKOUT_MAX_ATTEMPTS: int = 5
    ACCOUNT_LOCKOUT_MINUTES: int = 15
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    FRONTEND_URL: str = "http://localhost:3000"
    COOLDOWN_DAYS: int = 90
    ESCALATION_MINUTES: int = 10
    ALERT_MAX_PER_HOUR: int = 5
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_FROM_NUMBER: str = ""
    TWILIO_WHATSAPP_FROM: str = ""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "production"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def requires_db_ssl(self) -> bool:
        if self.DATABASE_SSL:
            return True
        url = self.DATABASE_URL.strip()
        if not url.startswith(("mysql://", "mysql+pymysql://")):
            return False
        parsed = urlsplit(url)
        for key, val in parse_qsl(parsed.query, keep_blank_values=True):
            if key.lower() in ("ssl-mode", "ssl_mode", "ssl"):
                return val.strip().lower() not in ("", "false", "0", "disabled", "none")
        return False

    @property
    def sqlalchemy_url(self) -> str:
        url = self.DATABASE_URL.strip()
        if url.startswith("sqlite:///./"):
            filename = url.removeprefix("sqlite:///./")
            return f"sqlite:///{(BASE_DIR / filename).as_posix()}"
        if url.startswith(("mysql://", "mysql+pymysql://")):
            if url.startswith("mysql://"):
                url = "mysql+pymysql://" + url.removeprefix("mysql://")
            parsed = urlsplit(url)
            filtered_qs = [
                (k, v)
                for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                if k.lower() not in ("ssl-mode", "ssl_mode", "ssl")
            ]
            if not any(k.lower() == "charset" for k, _ in filtered_qs):
                filtered_qs.append(("charset", "utf8mb4"))
            return urlunsplit(
                (parsed.scheme, parsed.netloc, parsed.path, urlencode(filtered_qs), parsed.fragment)
            )
        return url

    @model_validator(mode="after")
    def _validate_runtime_environment(self):
        if self.is_production and self.sqlalchemy_url.startswith("sqlite"):
            raise ValueError(
                "SQLite is not supported in production. Set DATABASE_URL to a hosted MySQL "
                "connection string (mysql+pymysql://...)."
            )
        return self


settings = Settings()
