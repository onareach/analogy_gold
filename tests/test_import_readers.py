"""The JSON Lines and CSV readers return records exactly as the file gives them.

No database is needed. The files are written here as bytes so that line
endings and trailing spaces are exactly what the test says they are.
"""

from __future__ import annotations

import json

import pytest

from analogy_gold.importing.readers import SourceFileError, read_csv, read_jsonl, read_records
from analogy_gold.importing.verify import _csv_rows

LINE_SEPARATOR = "\u2028"  # a character that str.splitlines() treats as a line break
ZERO_WIDTH_SPACE = "\u200b"

JSONL = (
    '{"stem": ["Beirut", "Lebanon"], "answer": 3, '
    '"choice": [["Nigeria", "naira"], ["public ", "state"], ["", " x"]], "prefix": "capital-world"}\n'
    '{"id": "328e33-en", "choices": {"label": ["A", "B"], "text": ["abacus:computer", "\\n"]}, '
    '"relation": [[["paddy", "rice", "R2.3"]], [], [[]]], "answerKey": "A"}\n'
    '{"stem": ["caf\u00e9", "sea' + ZERO_WIDTH_SPACE + 'water' + LINE_SEPARATOR + 'more"], '
    '"answer": 0, "choice": [], "prefix": null}'
).encode("utf-8")  # no line break after the last record

CSV = (
    "Index,Sentence,Options,Label\r\n"
    '0,"He said ""go"", and left.","A. one\nB. two\nC. three\nD. four",C\r\n'
    "1,  padded  ,,\r\n"
    '2,"spans\r\ntwo lines",x,""'
).encode("utf-8")  # rows end with CR LF; cells contain LF and CR LF; no final line break

CSV_EXPECTED = [
    {
        "Index": "0",
        "Sentence": 'He said "go", and left.',
        "Options": "A. one\nB. two\nC. three\nD. four",
        "Label": "C",
    },
    {"Index": "1", "Sentence": "  padded  ", "Options": "", "Label": ""},
    {"Index": "2", "Sentence": "spans\r\ntwo lines", "Options": "x", "Label": ""},
]


# ---- JSON Lines ----------------------------------------------------------


def test_jsonl_keeps_names_values_order_and_position():
    records = read_jsonl(JSONL)
    assert [r.record_no for r in records] == [1, 2, 3]

    first = records[0].fields
    assert list(first) == ["stem", "answer", "choice", "prefix"]
    assert first["stem"] == ["Beirut", "Lebanon"]  # capitals kept
    assert first["choice"] == [["Nigeria", "naira"], ["public ", "state"], ["", " x"]]  # order, spaces, empty text
    assert first["answer"] == 3

    second = records[1].fields
    assert second["choices"]["text"] == ["abacus:computer", "\n"]  # a choice that is only a line break
    assert second["relation"] == [[["paddy", "rice", "R2.3"]], [], [[]]]  # irregular nesting

    third = records[2].fields
    assert third["stem"] == ["café", f"sea{ZERO_WIDTH_SPACE}water{LINE_SEPARATOR}more"]
    assert third["prefix"] is None


def test_jsonl_stored_text_is_the_line_as_written():
    lines = JSONL.decode("utf-8").split("\n")
    assert [r.json_text for r in read_jsonl(JSONL)] == lines


def test_jsonl_final_line_break_is_optional():
    assert len(read_jsonl(JSONL + b"\n")) == len(read_jsonl(JSONL)) == 3


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b'{"a": 1}\n\n{"a": 2}\n', "line 2 is blank"),
        (b'{"a": 1}\n{"a": \n', "line 2 is not valid JSON"),
        (b'{"a": 1}\n[1, 2]\n', "line 2 is not a JSON object"),
        (b'{"a": 1, "a": 2}\n', "field name repeated"),
        (b'{"a": NaN}\n', "NaN is not a JSON value"),
        (b'{"a": "\xff"}\n', "not valid UTF-8"),
        (b'\xef\xbb\xbf{"a": 1}\n', "byte-order mark"),
    ],
)
def test_jsonl_malformed_file_is_refused(data, message):
    with pytest.raises(SourceFileError, match=message):
        read_jsonl(data)


# ---- CSV -----------------------------------------------------------------


def test_csv_keeps_names_values_and_position():
    records = read_csv(CSV)
    assert [r.record_no for r in records] == [1, 2, 3]  # a row spanning lines counts once
    assert [r.fields for r in records] == CSV_EXPECTED
    assert [list(r.fields) for r in records] == [["Index", "Sentence", "Options", "Label"]] * 3


def test_csv_stored_text_holds_every_value_as_text():
    assert [json.loads(r.json_text) for r in read_csv(CSV)] == CSV_EXPECTED


def test_csv_line_endings_do_not_change_the_records():
    with_lf = CSV.replace(b"\r\n", b"\n").replace(b"spans\ntwo", b"spans\r\ntwo") + b"\n"
    assert [r.fields for r in read_csv(with_lf)] == CSV_EXPECTED


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "no header row"),
        (b"a,b\n1,2\n3\n", "record 2 .* has 1 cells; the header has 2"),
        (b"a,b\n1,2,3\n", "record 1 .* has 3 cells; the header has 2"),
        (b"a,b\n1,2\n\n3,4\n", "record 2 .* has 0 cells"),
        (b'a,b\n1,"never closed\n', "not readable as CSV"),
        (b'a,b\n1,"closed"then more\n', "not readable as CSV"),
        (b"a,a\n1,2\n", "header repeats a field name: a"),
        (b"\xef\xbb\xbfa,b\n1,2\n", "byte-order mark"),
    ],
)
def test_csv_malformed_file_is_refused(data, message):
    with pytest.raises(SourceFileError, match=message):
        read_csv(data)


def test_second_csv_parser_agrees_with_the_reader():
    """verify.py reads CSV with its own parser. Both must see the same cells."""
    rows = _csv_rows(CSV.decode("utf-8"))
    assert rows[0] == ["Index", "Sentence", "Options", "Label"]
    assert [dict(zip(rows[0], row)) for row in rows[1:]] == CSV_EXPECTED


# ---- Choosing a reader ---------------------------------------------------


def test_reader_is_chosen_by_stated_serialization():
    assert len(read_records(JSONL, "jsonl")) == 3
    assert len(read_records(CSV, "csv")) == 3
    with pytest.raises(SourceFileError, match="no reader for serialization 'parquet'"):
        read_records(b"", "parquet")
