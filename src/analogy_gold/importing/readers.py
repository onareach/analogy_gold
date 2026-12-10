"""Read the records of a source file, without interpreting them.

Two serializations are supported: JSON Lines and CSV. Which one applies is
stated in the import configuration. It is never guessed from the file name.

A reader turns the bytes of a file into a list of records. Each record has:

- its position in the file, counting from 1;
- its fields, under their original names, for looking up an identifier;
- the JSON text that will be stored in tbl_import_record.content.

Nothing is trimmed, re-cased, re-ordered or corrected. A file that cannot be
read completely and unambiguously is refused as a whole.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from typing import Any, Callable

# The csv module refuses cells longer than 131,072 characters unless told
# otherwise. Source cells may hold long texts.
csv.field_size_limit(2**31 - 1)

_BYTE_ORDER_MARK = "\ufeff"


class SourceFileError(Exception):
    """The file cannot be read as the stated serialization."""


@dataclass(frozen=True)
class SourceRecord:
    record_no: int  # position in the file, counting from 1
    fields: dict[str, Any]  # original field names and values
    json_text: str  # the record as JSON text, for tbl_import_record.content


def _decode(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SourceFileError(f"not valid UTF-8 at byte {exc.start}") from exc
    if text.startswith(_BYTE_ORDER_MARK):
        raise SourceFileError("begins with a byte-order mark, which is not handled")
    return text


def _object_without_repeated_names(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        names = [name for name, _ in pairs]
        repeated = sorted({name for name in names if names.count(name) > 1})
        raise ValueError(f"field name repeated in one object: {', '.join(repeated)}")
    return fields


def _refuse_constant(name: str) -> None:
    raise ValueError(f"{name} is not a JSON value")


def read_jsonl(data: bytes) -> list[SourceRecord]:
    """One record per line. record_no is the line number.

    The stored JSON text is the line exactly as the source wrote it, so the
    database, not this program, converts its values.
    """
    lines = _decode(data).split("\n")  # not splitlines(): it also splits inside values
    if lines[-1] == "":
        lines.pop()  # the file ended with a line break
    records = []
    for record_no, line in enumerate(lines, start=1):
        if not line.strip():
            raise SourceFileError(f"line {record_no} is blank")
        try:
            fields = json.loads(
                line,
                object_pairs_hook=_object_without_repeated_names,
                parse_constant=_refuse_constant,
            )
        except ValueError as exc:
            raise SourceFileError(f"line {record_no} is not valid JSON: {exc}") from exc
        if not isinstance(fields, dict):
            raise SourceFileError(f"line {record_no} is not a JSON object")
        records.append(SourceRecord(record_no, fields, line))
    return records


def read_csv(data: bytes) -> list[SourceRecord]:
    """One record per row. The first row gives the field names.

    record_no counts rows after the header. A row whose cells contain line
    breaks is still one record. Every value is the text of its cell; an empty
    cell is empty text.
    """
    reader = csv.reader(io.StringIO(_decode(data), newline=""), strict=True)
    try:
        header = next(reader, None)
        if header is None:
            raise SourceFileError("has no header row")
        repeated = sorted({name for name in header if header.count(name) > 1})
        if repeated:
            raise SourceFileError(f"header repeats a field name: {', '.join(repeated)}")
        records = []
        for record_no, row in enumerate(reader, start=1):
            if len(row) != len(header):
                raise SourceFileError(
                    f"record {record_no} (ending at line {reader.line_num}) has "
                    f"{len(row)} cells; the header has {len(header)}"
                )
            fields = dict(zip(header, row))
            records.append(SourceRecord(record_no, fields, json.dumps(fields, ensure_ascii=False)))
    except csv.Error as exc:
        raise SourceFileError(f"not readable as CSV near line {reader.line_num}: {exc}") from exc
    return records


READERS: dict[str, Callable[[bytes], list[SourceRecord]]] = {
    "jsonl": read_jsonl,
    "csv": read_csv,
}


def read_records(data: bytes, serialization: str) -> list[SourceRecord]:
    try:
        reader = READERS[serialization]
    except KeyError:
        raise SourceFileError(
            f"no reader for serialization {serialization!r}; available: {', '.join(sorted(READERS))}"
        ) from None
    return reader(data)
