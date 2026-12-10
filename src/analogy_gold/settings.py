"""Configuration from environment / .env. Does not import AEH or other local projects."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_ROOT = Path(__file__).resolve().parents[2]  # analogy_gold/

# Retained copies of original source files. tbl_import_file.stored_path is relative
# to this folder.
RAW_DIR = PACKAGE_ROOT / "data" / "raw"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PACKAGE_ROOT / ".env"),
        env_file_encoding="utf-8",
        env_prefix="ANALOGY_GOLD_",
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql://analogy_gold:analogy_gold_local_dev@127.0.0.1:55432/analogy_gold",
        description="Primary workbench database (project-local cluster on 127.0.0.1:55432).",
    )
    test_database_url: str = Field(
        default="postgresql://analogy_gold:analogy_gold_local_dev@127.0.0.1:55432/analogy_gold_test",
    )


def get_settings() -> Settings:
    return Settings()
