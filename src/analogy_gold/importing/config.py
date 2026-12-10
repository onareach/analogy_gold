"""The import configuration: a TOML file that describes what to import.

It lists sources, datasets and files. Each entry supplies the values of one
row of tbl_import_source, tbl_import_dataset or tbl_import_file. For every file it also
states the size, checksum and number of records that are expected, so the
import can check the retained file before reading it.

See config/import_aeh_benchmarks.toml for a complete example.
"""

from __future__ import annotations

import re
import tomllib
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ConfigError(Exception):
    """The import configuration cannot be used as written."""


class _Entry(BaseModel):
    # A misspelled setting is an error, not something to ignore.
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class SourceEntry(_Entry):
    key: str  # used only inside the configuration, to link files to this source
    name: str
    location: str | None = None
    revision: str | None = None
    citation: str | None = None
    license: str | None = None
    acquired_on: date | None = None
    notes: str | None = None


class DatasetEntry(_Entry):
    name: str  # unique in the database; files refer to the dataset by this name
    description: str | None = None
    creators: str | None = None
    citation: str | None = None
    license: str | None = None
    notes: str | None = None


class FileEntry(_Entry):
    source: str  # key of a [[source]] entry
    dataset: str  # name of a [[dataset]] entry
    path_in_source: str
    stored_path: str  # relative to the retained-files folder
    file_role: str
    split_label: str | None = None
    serialization: Literal["jsonl", "csv"]
    record_layout: str
    record_id_field: str | None = None
    notes: str | None = None
    # What the retained file is expected to be. Checked before anything is read.
    byte_size: int = Field(ge=0)
    sha256: str
    record_count: int = Field(ge=0)


class ImportConfig(_Entry):
    sources: list[SourceEntry] = Field(alias="source")
    datasets: list[DatasetEntry] = Field(alias="dataset")
    files: list[FileEntry] = Field(alias="file")

    @model_validator(mode="after")
    def _entries_agree(self) -> "ImportConfig":
        problems: list[str] = []

        def repeated(values: list) -> list:
            return sorted({v for v in values if values.count(v) > 1})

        for key in repeated([s.key for s in self.sources]):
            problems.append(f"source key {key!r} is used more than once")
        for name in repeated([d.name for d in self.datasets]):
            problems.append(f"dataset name {name!r} is used more than once")
        for path in repeated([f.stored_path for f in self.files]):
            problems.append(f"stored_path {path!r} is listed more than once")
        for source, path in repeated([(f.source, f.path_in_source) for f in self.files]):
            problems.append(f"path_in_source {path!r} is listed more than once for source {source!r}")

        source_keys = {s.key for s in self.sources}
        dataset_names = {d.name for d in self.datasets}
        for f in self.files:
            if f.source not in source_keys:
                problems.append(f"{f.stored_path}: no [[source]] has key {f.source!r}")
            if f.dataset not in dataset_names:
                problems.append(f"{f.stored_path}: no [[dataset]] is named {f.dataset!r}")
            if not _SHA256.match(f.sha256):
                problems.append(f"{f.stored_path}: sha256 must be 64 lowercase hexadecimal characters")
        if problems:
            raise ValueError("; ".join(problems))
        return self


def parse_import_config(data: dict) -> ImportConfig:
    try:
        return ImportConfig.model_validate(data)
    except ValidationError as exc:
        lines = [
            f"{'.'.join(str(part) for part in err['loc']) or 'configuration'}: {err['msg']}"
            for err in exc.errors()
        ]
        raise ConfigError("\n".join(lines)) from exc


def load_import_config(path: Path) -> ImportConfig:
    try:
        with open(path, "rb") as handle:
            data = tomllib.load(handle)
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc.strerror}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path} is not valid TOML: {exc}") from exc
    return parse_import_config(data)
