"""The AEH benchmarks, imported from the retained files and normalized.

One test, on the real material. It imports the 19 retained files into the
test database, normalizes them, runs the independent verification, and
compares the totals with the reconciliation recorded in docs/normalizing.md,
including the classifications and relation annotations the sources supply.

data/raw/ is not in Git, so the test is skipped where the files are absent.
It takes about a minute.
"""

from __future__ import annotations

import pytest

import analogy_builders as b
from analogy_gold.importing import load_import_config, run_import
from analogy_gold.normalizing import normalize, verify_normalization
from analogy_gold.settings import PACKAGE_ROOT, RAW_DIR

AEH_BENCHMARKS = PACKAGE_ROOT / "config" / "import_aeh_benchmarks.toml"

# dataset: (records, questions, choices, questions linked to a mapping)
BY_DATASET = {
    "SAT": (374, 374, 1_870, 0), "U2": (252, 252, 1_079, 0), "U4": (480, 480, 1_998, 0),
    "Google": (550, 550, 2_200, 0), "BATS": (1_998, 1_998, 7_992, 0), "SCAN": (1_794, 1_794, 133_302, 1_794),
    "E-KAR": (380, 380, 1_520, 0), "AnaloBench": (2_800, 2_800, 11_200, 0), "ARN": (1_095, 1_095, 2_190, 0),
}


# scheme: (dataset, field, labels supplied by the source, different labels)
BY_SCHEME = {
    "SAT question note": ("SAT", "prefix", 374, 185), "U2 grade": ("U2", "prefix", 252, 9),
    "U4 level": ("U4", "prefix", 480, 5), "Google relation category": ("Google", "prefix", 550, 14),
    "BATS relation file": ("BATS", "prefix", 1_998, 40), "SCAN question analogy type": ("SCAN", "prefix", 1_794, 2),
    "ARN analogy level": ("ARN", "analogy_level", 1_095, 2),
    "ARN distractor similarity": ("ARN", "distractor_similarity", 1_095, 2),
}


@pytest.mark.db
def test_the_imported_benchmarks_normalize_to_the_reconciled_totals(conn):
    config = load_import_config(AEH_BENCHMARKS)
    missing = [f.stored_path for f in config.files if not (RAW_DIR / f.stored_path).is_file()]
    if missing:
        pytest.skip(f"{len(missing)} retained files are not present under {RAW_DIR}")
    run_import(conn, config, RAW_DIR)
    conn.commit()
    imported = b.rows(conn, "SELECT import_record_id, import_file_id, record_no, original_record_id, content::text AS content "
                            "FROM tbl_import_record ORDER BY import_record_id")

    report = normalize(conn)
    conn.commit()
    assert (report.total("questions_created"), report.total("choices_created")) == (9_723, 163_351)
    assert (report.total("mappings_created"), report.total("correspondences_created")) == (65 + 45, 451 + 496)
    (link,) = report.links
    assert (link.mappings, link.links_created, link.questions_fitting_no_mapping,
            link.questions_fitting_several_mappings) == (45, 1_794, 0, 0)
    assert report.information_created == {
        "classification schemes": 8, "question classifications": 7_638, "relation labels": 28,
        "relation annotations": 1_492, "relation annotation terms": 3_114}

    verification = verify_normalization(conn)
    assert verification.ok, [(c.name, c.exceptions) for c in verification.checks if not c.ok]
    assert {d["dataset"]: (d["records"], d["questions"], d["choices"], d["linked_to_a_mapping"])
            for d in verification.by_dataset} == BY_DATASET
    assert all(d["designated_correct"] == d["questions"] for d in verification.by_dataset)  # one answer for each
    assert [(f["source"], f["records"], f["mappings"], f["correspondences"], f["questions_linked"])
            for f in verification.mapping_files] == [
        ("relbert/scientific_and_creative_analogy", 45, 45, 496, 1_794),
        ("taczin/SCAN_analogies", 451, 65, 451, 0)]

    totals = verification.totals
    # The benchmark questions by themselves.
    assert (totals["questions"], totals["choices"], totals["expressions_in_questions"], totals["pairings_in_questions"]) == (
        9_723, 163_351, 19_270, 161_276)
    # The whole repository: the questions' expressions, and 659 systems and phenomena that only mappings use.
    assert (totals["expressions"], totals["pairings"], totals["system_analogies"], totals["system_correspondences"],
            totals["system_analogy_questions"]) == (19_929, 161_276, 110, 947, 1_794)
    # One origin for each imported record, and one of ours for the links. Nothing else.
    assert (totals["origins"], totals["origins_from_records"]) == (10_220, 10_219)
    assert (totals["assertions"], totals["expression_origins"], totals["derivations"]) == (0, 0, 0)

    # What the sources supply about their questions: every label and every annotation, and nothing of ours.
    assert {s["scheme"]: (s["dataset"], s["field"], s["from_source"], s["different_labels"])
            for s in verification.by_scheme} == BY_SCHEME
    assert all(s["ours"] == 0 for s in verification.by_scheme)
    assert (totals["classification_schemes"], totals["question_classifications"],
            totals["source_question_classifications"]) == (8, 7_638, 7_638)
    assert verification.by_vocabulary == [{
        "vocabulary": "E-KAR", "labels": 28, "documented": 28, "used": 27, "annotations": 1_492,
        "of_bases": 396, "of_choices": 1_096, "of_expressions_alone": 0}]
    assert (totals["relation_labels"], totals["relation_annotations"], totals["source_relation_annotations"],
            totals["relation_annotation_terms"]) == (28, 1_492, 1_492, 3_114)
    unused = b.rows(conn, "SELECT source_label, relation_name, interpretation_note FROM vw_relation_labels "
                          "WHERE annotation_count = 0")
    assert [(u["source_label"], u["relation_name"]) for u in unused] == [("R5.3", "sufficient_to")]
    assert unused[0]["interpretation_note"].startswith("No imported E-KAR record writes this code.")
    assert b.one(conn, "SELECT sum(source_classifications) AS n FROM vw_classification_schemes")["n"] == 7_638
    assert b.rows(conn, "SELECT label, count(*) AS n FROM vw_question_classifications "
                        "WHERE scheme_name = 'SCAN question analogy type' GROUP BY label ORDER BY label") == [
        {"label": "metaphor", "n": 1_405}, {"label": "science", "n": 389}]

    # Each annotation is shown once, at the place it was given for.
    assert b.count(conn, "vw_expression_relations") == 1_492
    assert b.count(conn, "vw_question_classifications") == 7_638
    lines = b.one(conn, """
        SELECT (SELECT sum(cardinality(string_to_array(source_base_relations, E'\n'))) FROM vw_analogy_questions) AS of_bases,
               (SELECT sum(cardinality(string_to_array(choice_source_relations, E'\n'))) FROM vw_analogy_questions) AS of_choices,
               (SELECT sum(cardinality(string_to_array(source_target_relations, E'\n'))) FROM vw_analogy_question_choices) AS by_choice,
               (SELECT sum(cardinality(string_to_array(source_classifications, E'\n'))) FROM vw_analogy_questions) AS labels
    """)
    assert (lines["of_bases"], lines["of_choices"], lines["by_choice"], lines["labels"]) == (396, 1_096, 1_096, 7_638)
    clock = b.one(conn, "SELECT * FROM vw_analogy_questions WHERE original_record_id = '8e69db-en'")
    assert clock["source_base_relations"].split("\n")[0] == "clockwork : alarm clock — R2.3 part_of"

    # Where an annotated term stands twice in its expression, both positions are shown; none is chosen.
    assert [(r["expression"], r["annotated_terms"], r["term_positions"]) for r in b.rows(conn, """
        SELECT expression, annotated_terms, term_positions FROM vw_expression_relations
        WHERE term_positions_ambiguous ORDER BY relation_no""")] == [
        ("bucket : iron bucket : bucket", "bucket : iron bucket", "1 or 3, 2"),
        ("bucket : iron bucket : bucket", "bucket : iron bucket : bucket", "1 or 3, 2, 1 or 3")]
    assert b.one(conn, "SELECT count(*) AS n FROM vw_expression_relations WHERE term_positions LIKE '%%?%%'")["n"] == 4

    # The views show each thing once.
    assert b.count(conn, "vw_analogy_questions") == 9_723
    assert b.count(conn, "vw_analogy_question_choices") == 163_351
    assert b.count(conn, "vw_base_targets") == 161_276
    assert b.one(conn, "SELECT sum(choice_count) AS n FROM vw_analogy_questions")["n"] == 163_351
    assert b.one(conn, "SELECT sum(times_offered_as_choice) AS n FROM vw_base_targets")["n"] == 163_351
    assert b.count(conn, "vw_analogy_conflicts") == 0 and b.count(conn, "vw_analogy_assertions") == 0

    # A second run changes nothing, and the imported records are as they were.
    counts = {name: value for name, value in totals.items()}
    again = normalize(conn)
    assert not again.changed_anything
    assert verify_normalization(conn).totals == counts
    assert b.rows(conn, "SELECT import_record_id, import_file_id, record_no, original_record_id, content::text AS content "
                        "FROM tbl_import_record ORDER BY import_record_id") == imported
