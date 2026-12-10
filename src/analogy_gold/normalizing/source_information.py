"""The source-information configuration: a TOML file read by the normalization.

It supplies what the imported records do not hold about the information the
sources supply with their questions:

- for each field of a dataset's records that classifies its questions, our
  name and description of the scheme;
- for each vocabulary of relation labels, what its authors have documented
  of each label, and what in that is our reading.

The labels themselves are never taken from this file. They are read from the
imported records.

See config/source_information.toml.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from analogy_gold.settings import PACKAGE_ROOT

DEFAULT_PATH = PACKAGE_ROOT / "config" / "source_information.toml"


class SourceInformationError(Exception):
    """The source-information configuration cannot be used as written."""


class _Entry(BaseModel):
    # A misspelled setting is an error, not something to ignore.
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class SchemeEntry(_Entry):
    dataset: str  # the dataset's name in tbl_import_dataset
    field: str = Field(min_length=1)  # the field that holds the label, as the source names it
    name: str = Field(min_length=1)  # our name for the scheme
    description: str | None = None


class LabelEntry(_Entry):
    source_label: str = Field(min_length=1)  # the label as the source's records write it
    relation_name: str | None = None  # the three that follow are the authors', in their wording
    relation_group: str | None = None
    definition: str | None = None
    interpretation_note: str | None = None  # replaces the vocabulary's note for this label


class VocabularyEntry(_Entry):
    name: str = Field(min_length=1)
    documented_in: str | None = None
    interpretation_note: str | None = None  # what, in every row, is our reading
    labels: list[LabelEntry] = Field(default_factory=list, alias="label")


class SourceInformation(_Entry):
    classification_schemes: list[SchemeEntry] = Field(default_factory=list, alias="classification_scheme")
    relation_vocabularies: list[VocabularyEntry] = Field(default_factory=list, alias="relation_vocabulary")

    @model_validator(mode="after")
    def _entries_agree(self) -> "SourceInformation":
        problems: list[str] = []

        def repeated(values: list) -> list:
            return sorted({v for v in values if values.count(v) > 1})

        for name in repeated([s.name for s in self.classification_schemes]):
            problems.append(f"scheme name {name!r} is used more than once")
        for dataset, name in repeated([(s.dataset, s.field) for s in self.classification_schemes]):
            problems.append(f"field {name!r} of dataset {dataset!r} has more than one scheme")
        for name in repeated([v.name for v in self.relation_vocabularies]):
            problems.append(f"relation vocabulary {name!r} is listed more than once")
        for vocabulary in self.relation_vocabularies:
            for label in repeated([entry.source_label for entry in vocabulary.labels]):
                problems.append(f"label {label!r} of vocabulary {vocabulary.name!r} is listed more than once")
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def schemes_of(self, dataset: str) -> list[SchemeEntry]:
        return [s for s in self.classification_schemes if s.dataset == dataset]

    def vocabulary(self, name: str) -> VocabularyEntry | None:
        return next((v for v in self.relation_vocabularies if v.name == name), None)


def parse_source_information(data: dict) -> SourceInformation:
    try:
        return SourceInformation.model_validate(data)
    except ValidationError as exc:
        lines = [
            f"{'.'.join(str(part) for part in err['loc']) or 'configuration'}: {err['msg']}"
            for err in exc.errors()
        ]
        raise SourceInformationError("\n".join(lines)) from exc


def load_source_information(path: Path = DEFAULT_PATH) -> SourceInformation:
    try:
        with open(path, "rb") as handle:
            data = tomllib.load(handle)
    except OSError as exc:
        raise SourceInformationError(f"cannot read {path}: {exc.strerror}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise SourceInformationError(f"{path} is not valid TOML: {exc}") from exc
    return parse_source_information(data)
