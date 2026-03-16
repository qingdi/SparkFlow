"""Core configuration management."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# .env 放在 backend/ 下，与 config.py 相对路径：backend/core -> backend
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # LLM Configuration
    API_TYPE: str = "anthropic"  # Options: "openai", "anthropic"
    MODEL_NAME: str = "claude-sonnet-4-20250514"

    # OpenAI API
    OPENAI_API_KEY: str = ""

    # Anthropic API
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_API_BASE: str = "https://api.anthropic.com"

    # Twitter API (Optional)
    TWITTER_API_KEY: str = ""
    TWITTER_API_SECRET: str = ""
    TWITTER_ACCESS_TOKEN: str = ""
    TWITTER_ACCESS_SECRET: str = ""
    TWITTER_BEARER_TOKEN: str = ""

    # Reddit API (Optional)
    REDDIT_CLIENT_ID: str = ""
    REDDIT_CLIENT_SECRET: str = ""
    REDDIT_USER_AGENT: str = "sparkflow/1.0"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/sparkflow"
    REDIS_URL: str = "redis://localhost:6379"

    # Application
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    # 本地数据目录（ChromaDB、情报 JSON、上传文件等）。相对路径表示相对进程启动时的 cwd；部署时可设为绝对路径如 /var/lib/sparkflow
    DATA_DIR: str = "data"

    # Auth（登录用 JWT，不支持注册）
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 天

    # CORS：生产环境通过此变量配置允许来源（逗号分隔），如 https://app.example.com；不设则使用默认 localhost 列表
    CORS_ORIGINS: str = ""


# Global settings instance
settings = Settings()

# 生产环境默认 JWT 密钥（用于启动校验，禁止在生产使用）
_DEFAULT_JWT_SECRET = "change-me-in-production"


def get_data_dir() -> Path:
    """本地数据根目录（相对路径会按进程 cwd 解析为绝对路径）。"""
    return Path(settings.DATA_DIR).resolve()


def is_production() -> bool:
    """是否为生产环境（用于安全校验）。"""
    return settings.APP_ENV.strip().lower() == "production"


def require_production_security() -> None:
    """
    生产环境启动前安全校验：禁止默认 JWT 密钥、禁止开启 DEBUG。
    若校验不通过则抛出 RuntimeError，阻止启动。
    """
    if not is_production():
        return
    if settings.JWT_SECRET_KEY.strip() == _DEFAULT_JWT_SECRET:
        raise RuntimeError(
            "生产环境禁止使用默认 JWT_SECRET_KEY，请在环境变量中设置 JWT_SECRET_KEY"
        )
    if settings.APP_DEBUG:
        raise RuntimeError("生产环境禁止开启 APP_DEBUG，请设置 APP_DEBUG=false")
