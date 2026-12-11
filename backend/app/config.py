from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="INSUREIQ_")
    artifacts: Path = Path("artifacts/v1")
    metadata_sha256: str = Field(
        default="306a36d9697b25eee224e5e4daefc5574c40ab427899f27469bc0da6f4d8b671",
        pattern="^[a-f0-9]{64}$",
    )
    database_url: SecretStr = SecretStr("sqlite:///artifacts/insureiq.db")
    metrics_token: SecretStr | None = None
    origins: list[str] = ["http://localhost:3000"]
    batch_limit: int = Field(ge=1, le=500, default=50)
    requests_per_minute: int = Field(ge=1, le=10000, default=60)

    @field_validator("origins")
    @classmethod
    def explicit_origins(cls, values: list[str]) -> list[str]:
        if any("*" in v or not v.startswith(("https://", "http://")) for v in values):
            raise ValueError("Use explicit origins")
        return values
