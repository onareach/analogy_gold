"""The import configuration file: its checks, and the configuration shipped
for the AEH benchmarks."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from analogy_gold.importing import load_import_config, run_import, verify_imports
from analogy_gold.importing.config import ConfigError, parse_import_config
from analogy_gold.settings import PACKAGE_ROOT, RAW_DIR

AEH_BENCHMARKS = PACKAGE_ROOT / "config" / "import_aeh_benchmarks.toml"

SMALL = """
[[source]]
key = "pack"
name = "example/word_pack"
acquired_on = 2026-11-10

[[dataset]]
name = "WORDS"

[[file]]
source = "pack"
dataset = "WORDS"
path_in_source = "words/test.jsonl"
stored_path = "pack/words/test.jsonl"
file_role = "questions"
split_label = "test"
serialization = "jsonl"
record_layout = "word_question"
byte_size = 10
sha256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
record_count = 1
"""


def _load(tmp_path: Path, text: str):
    path = tmp_path / "import.toml"
    path.write_text(text, encoding="utf-8")
    return load_import_config(path)


def test_configuration_file_is_read(tmp_path):
    config = _load(tmp_path, SMALL)
    assert config.sources[0].acquired_on == date(2026, 11, 10)
    assert config.sources[0].revision is None  # settings left out are empty
    assert config.files[0].stored_path == "pack/words/test.jsonl"
    assert config.files[0].record_id_field is None


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('source = "pack"', 'source = "elsewhere"', "no \\[\\[source\\]\\] has key 'elsewhere'"),
        ('dataset = "WORDS"', 'dataset = "OTHER"', "no \\[\\[dataset\\]\\] is named 'OTHER'"),
        ('serialization = "jsonl"', 'serialization = "parquet"', "file.0.serialization"),
        ('sha256 = "aaaa', 'sha256 = "AAAA', "sha256 must be 64 lowercase hexadecimal characters"),
        ("record_count = 1", "record_count = -1", "file.0.record_count"),
        ('split_label = "test"', 'split = "test"', "file.0.split: Extra inputs are not permitted"),
        ('file_role = "questions"\n', "", "file.0.file_role: Field required"),
        ("byte_size = 10\n", "", "file.0.byte_size: Field required"),
        ('name = "WORDS"', 'name = "WORDS"\n\n[[dataset]]\nname = "WORDS"', "dataset name 'WORDS' is used more than once"),
        ("record_count = 1", "record_count = 1 1", "is not valid TOML"),
    ],
)
def test_mistake_in_the_configuration_is_reported(tmp_path, old, new, message):
    assert old in SMALL
    with pytest.raises(ConfigError, match=message):
        _load(tmp_path, SMALL.replace(old, new))


def test_file_listed_twice_is_reported():
    entry = {"source": "pack", "dataset": "WORDS", "path_in_source": "a.jsonl", "stored_path": "pack/a.jsonl",
             "file_role": "questions", "serialization": "jsonl", "record_layout": "x",
             "byte_size": 1, "sha256": "a" * 64, "record_count": 1}
    with pytest.raises(ConfigError, match="stored_path 'pack/a.jsonl' is listed more than once"):
        parse_import_config({"source": [{"key": "pack", "name": "p"}], "dataset": [{"name": "WORDS"}],
                             "file": [entry, dict(entry)]})


def test_missing_configuration_file_is_reported(tmp_path):
    with pytest.raises(ConfigError, match="cannot read"):
        load_import_config(tmp_path / "absent.toml")


# ---- The configuration for the AEH benchmarks -----------------------------


def test_aeh_benchmark_configuration_has_the_agreed_scope():
    config = load_import_config(AEH_BENCHMARKS)

    assert (len(config.sources), len(config.datasets), len(config.files)) == (6, 9, 19)
    assert sum(f.record_count for f in config.files) == 10_219

    def records(dataset: str, role: str = "questions") -> int:
        return sum(f.record_count for f in config.files if f.dataset == dataset and f.file_role == role)

    assert {d.name: records(d.name) for d in config.datasets} == {
        "SAT": 374, "U2": 252, "U4": 480, "Google": 550, "BATS": 1998,
        "SCAN": 1794, "E-KAR": 380, "AnaloBench": 2800, "ARN": 1095}
    assert records("SCAN", "mappings") == 45 + 451

    # E-KAR's files are named .json but hold JSON Lines.
    assert {f.serialization for f in config.files if f.stored_path.endswith(".json")} == {"jsonl"}
    assert all(f.stored_path.startswith(f.source + "/") for f in config.files)


@pytest.mark.db
def test_retained_benchmark_files_import_completely_and_verify(conn):
    """Imports the real retained files into the test database.

    data/raw/ is not in Git, so this is skipped where the files are absent.
    """
    config = load_import_config(AEH_BENCHMARKS)
    missing = [f.stored_path for f in config.files if not (RAW_DIR / f.stored_path).is_file()]
    if missing:
        pytest.skip(f"{len(missing)} retained files are not present under {RAW_DIR}")

    report = run_import(conn, config, RAW_DIR)
    assert (report.sources_created, report.datasets_created) == (6, 9)
    assert (report.files_imported, report.records_imported) == (19, 10_219)

    checks = verify_imports(conn, RAW_DIR)
    assert len(checks) == 19
    assert sum(c.records_compared for c in checks) == 10_219
    assert all(c.ok for c in checks), [(c.stored_path, c.problems) for c in checks if not c.ok]

    again = run_import(conn, config, RAW_DIR)
    assert (again.files_imported, again.sources_created, again.datasets_created) == (0, 0, 0)

    # The views show every record and every file once.
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) AS n, count(DISTINCT import_record_id) AS ids FROM vw_import_records")
        assert cur.fetchone() == {"n": 10_219, "ids": 10_219}
        cur.execute("SELECT dataset_name, file_role, count(*) AS n FROM vw_import_records GROUP BY 1, 2")
        assert {(r["dataset_name"], r["file_role"]): r["n"] for r in cur.fetchall()} == {
            ("SAT", "questions"): 374, ("U2", "questions"): 252, ("U4", "questions"): 480,
            ("Google", "questions"): 550, ("BATS", "questions"): 1998, ("SCAN", "questions"): 1794,
            ("SCAN", "mappings"): 496, ("E-KAR", "questions"): 380, ("AnaloBench", "questions"): 2800,
            ("ARN", "questions"): 1095}
        cur.execute("SELECT count(*) AS n, count(DISTINCT import_file_id) AS ids, sum(record_count) AS expected, "
                    "sum(imported_record_count) AS held, "
                    "count(*) FILTER (WHERE record_count <> imported_record_count) AS differing FROM vw_import_files")
        assert cur.fetchone() == {"n": 19, "ids": 19, "expected": 10_219, "held": 10_219, "differing": 0}
