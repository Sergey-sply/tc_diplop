from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

WORKDIR = Path(__file__).parent.parent.parent

env_path = WORKDIR.parent
static_path = str(WORKDIR.parent) + "/static"
coach_avatars_sub_dir = "uploads/coach_avatars"

class EnvBaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=f"{env_path}/.env",
        extra="ignore",
    )


class FastAPISettings(EnvBaseSettings):
    DOMAIN_HOST: str
    DOMAIN_PORT: int | None = None
    WORKERS: int = 4


class NatsBrokerSettings(EnvBaseSettings):
    NATS_URL: str
    NATS_PORT: int

    # JetStream
    js_stream: str
    js_subject: str
    js_durable: str

    TASKIQ_ADMIN_TOKEN: str

    @property
    def NATS_BROKER_URL(self):
        return f"nats://{self.NATS_URL}:{self.NATS_PORT}"


class DBSettings(EnvBaseSettings):
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASS: str
    DB_NAME: str

    @property
    def DATABASE_URL_asyncpg(self):
        # postgresql+asyncpg://postgres:postgres@localhost:5432/sa
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"


class JWTSettings(EnvBaseSettings):
    jwt_algorithm: str = "RS256"
    jwt_public_key: str
    jwt_private_key: str
    access_token_expire: int
    refresh_token_expire: int
    request_timeout_sec: int = 25


class MailSettings(EnvBaseSettings):
    mail_sender: str
    mail_password: str

class Settings(
    NatsBrokerSettings,
    DBSettings,
    FastAPISettings,
    JWTSettings,
    MailSettings
):
    @property
    def COOKIE_SETTINGS(self):
        return {
            "key": "refresh_token",
            "httponly": True,
            "secure": True,
            "samesite": "lax",
            "max_age": self.refresh_token_expire
        }

    @property
    def static_path(self):
        return static_path

    @property
    def coach_avatars_sub_dir(self):
        return coach_avatars_sub_dir

settings = Settings()