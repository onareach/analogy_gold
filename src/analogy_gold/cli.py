"""analogy-gold command-line interface."""

from __future__ import annotations

import json
from pathlib import Path

import click

from analogy_gold.db.connection import connect
from analogy_gold.db.migrate import apply_migrations, migrations_dir
from analogy_gold.importing import (
    ConfigError,
    ImportFailure,
    load_import_config,
    run_import,
    verify_imports,
)
from analogy_gold.normalizing import (
    INFORMATION_ADDED,
    NO_PROCEDURE,
    NormalizationFailure,
    normalize,
    verify_normalization,
)
from analogy_gold.settings import RAW_DIR, get_settings


def _dumps(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False, default=str)


def _table_counts(conn) -> str:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT (SELECT count(*) FROM tbl_import_source)  AS sources,
                   (SELECT count(*) FROM tbl_import_dataset) AS datasets,
                   (SELECT count(*) FROM tbl_import_file)    AS files,
                   (SELECT count(*) FROM tbl_import_record)  AS records
            """
        )
        row = cur.fetchone()
    return (
        f"tbl_import_source {row['sources']:,}   tbl_import_dataset {row['datasets']:,}   "
        f"tbl_import_file {row['files']:,}   tbl_import_record {row['records']:,}"
    )


def _analogy_counts(conn) -> str:
    names = (
        "tbl_expression", "tbl_expression_term", "tbl_base_target", "tbl_provenance", "tbl_analogy_assertion",
        "tbl_analogy_question", "tbl_question_choice", "tbl_system_analogy", "tbl_system_correspondence",
        "tbl_system_analogy_question", "tbl_classification_scheme", "tbl_question_classification",
        "tbl_relation_label", "tbl_expression_relation", "tbl_expression_relation_term",
    )
    with conn.cursor() as cur:
        cur.execute("SELECT " + ", ".join(f"(SELECT count(*) FROM {name}) AS {name}" for name in names))
        row = cur.fetchone()
    return "\n".join(f"    {name:<30}{row[name]:>9,}" for name in names)


def _table(rows: list[dict], columns: list[str]) -> str:
    """Rows as a plain table: text to the left, numbers to the right."""
    if not rows:
        return "    (none)"
    cells = [[f"{r[c]:,}" if isinstance(r[c], int) else str(r[c]) for c in columns] for r in rows]
    widths = [max(len(c), *(len(line[i]) for line in cells)) for i, c in enumerate(columns)]
    numeric = [isinstance(rows[0][c], int) for c in columns]

    def line(values: list[str]) -> str:
        return "    " + "  ".join(
            v.rjust(w) if is_number else v.ljust(w) for v, w, is_number in zip(values, widths, numeric)
        ).rstrip()

    return "\n".join([line(columns), *(line(values) for values in cells)])


@click.group()
@click.version_option(package_name="analogy-gold")
def main() -> None:
    """analogy_gold — PostgreSQL workbench for analogy material."""


@main.command("migrate")
def migrate_cmd() -> None:
    """Apply pending SQL migrations."""
    with connect() as conn:
        applied = apply_migrations(conn)
    click.echo(_dumps({"applied": applied or ["(none — already up to date)"]}))


@main.command("config-show")
def config_show() -> None:
    """Show where the application looks for its database and files."""
    s = get_settings()
    click.echo(
        _dumps(
            {
                "database": s.database_url.split("@")[-1],  # host/db only
                "test_database": s.test_database_url.split("@")[-1],
                "migrations_dir": str(migrations_dir()),
                "retained_files_dir": str(RAW_DIR),
            }
        )
    )


@main.command("import")
@click.argument("config_file", type=click.Path(exists=True, dir_okay=False, path_type=Path))
def import_cmd(config_file: Path) -> None:
    """Import the files described in CONFIG_FILE, as they are.

    Every file is checked before anything is written, and the whole import is
    one transaction: it either completes or changes nothing. Files that are
    already in the database are skipped.
    """
    try:
        config = load_import_config(config_file)
        with connect() as conn:
            report = run_import(conn, config, RAW_DIR)
            totals = _table_counts(conn)
    except (ConfigError, ImportFailure) as exc:
        raise click.ClickException(f"Nothing was imported.\n{exc}") from exc

    for f in report.files:
        click.echo(f"{f.status:<17}{f.record_count:>7,}  {f.dataset:<11} {f.stored_path}")
    click.echo(
        f"\nThis run: {report.files_imported} files and {report.records_imported:,} records "
        f"imported; {len(report.files) - report.files_imported} files already imported; "
        f"{report.sources_created} sources and {report.datasets_created} datasets created."
    )
    click.echo(f"Database now: {totals}")


@main.command("verify-imports")
def verify_imports_cmd() -> None:
    """Compare every imported record with its retained source file.

    Reads the files again with separate parsers and compares sizes, checksums,
    record counts, positions, identifiers and the content of every record.
    Changes nothing.
    """
    with connect() as conn:
        checks = verify_imports(conn, RAW_DIR)
        totals = _table_counts(conn)

    for c in checks:
        click.echo(
            f"{'ok' if c.ok else 'PROBLEM':<8}{c.records_compared:>7,}  {c.dataset:<11} {c.stored_path}"
        )
        for problem in c.problems:
            click.echo(f"        - {problem}")
    failed = [c for c in checks if not c.ok]
    click.echo(
        f"\n{len(checks)} files and {sum(c.records_compared for c in checks):,} records compared; "
        f"{len(checks) - len(failed)} files agree with their retained files, {len(failed)} do not."
    )
    click.echo(f"Database: {totals}")
    if failed:
        raise SystemExit(1)


@main.command("normalize")
def normalize_cmd() -> None:
    """Normalize the imported records into the analogy tables.

    Reads the import tables and nothing else, and never changes them. Every
    question becomes one question with its base and its answer choices as
    supplied; SCAN's two files become mappings and correspondences; SCAN's
    questions are associated with the repackaged mappings. The labels a
    source classifies its questions by, and its relation annotations, are
    added for every question, those normalized earlier included. No assertion
    is made. The whole run is one transaction: it either completes or changes
    nothing. What is already normalized is passed over and what is stored is
    never changed, so running it again adds nothing.
    """
    try:
        with connect() as conn:
            report = normalize(conn)
            totals = _analogy_counts(conn)
    except NormalizationFailure as exc:
        raise click.ClickException(f"Nothing was normalized.\n{exc}") from exc

    for f in report.files:
        made = []
        if f.questions_created:
            made.append(f"{f.questions_created:,} questions, {f.choices_created:,} choices")
        elif f.mappings_created:
            made.append(f"{f.mappings_created:,} mappings, {f.correspondences_created:,} correspondences")
        elif f.status == NO_PROCEDURE:
            made.append(f"layout {f.record_layout!r} is not normalized")
        if f.status in (INFORMATION_ADDED, "normalized") and (f.classifications_created or f.relations_created):
            made.append(
                f"{f.classifications_created:,} source classifications, {f.relations_created:,} relation annotations"
            )
        click.echo(
            f"{f.status:<20}{f.records:>7,}  {f.dataset:<11} {f.stored_path}"
            + "".join(f"\n{'':<29}{line}" for line in made)
        )

    click.echo(
        f"\nThis run: {report.total('questions_created'):,} questions, {report.total('choices_created'):,} choices, "
        f"{report.total('mappings_created'):,} mappings and {report.total('correspondences_created'):,} "
        f"correspondences made; {report.created['expressions']:,} expressions, "
        f"{report.created['expression terms']:,} expression terms, {report.created['pairings']:,} pairings and "
        f"{report.created['origins']:,} source origins added. No assertions are made."
    )
    info = report.information_created
    click.echo(
        f"Source information: {info['question classifications']:,} classifications of questions and "
        f"{info['relation annotations']:,} relation annotations with {info['relation annotation terms']:,} terms "
        f"added; {info['classification schemes']:,} classification schemes and {info['relation labels']:,} "
        "relation labels added."
    )
    for link in report.links:
        click.echo(
            f"Questions of {link.dataset} and the {link.mappings} mappings of {link.stored_path}: "
            f"{link.links_created:,} linked in this run; {link.questions_already_linked:,} were linked already; "
            f"not linked: {link.questions_fitting_no_mapping:,} fit no mapping, "
            f"{link.questions_fitting_several_mappings:,} fit several."
        )
    if not report.changed_anything:
        click.echo("Everything was already normalized. Nothing was changed.")
    click.echo(f"Analogy tables now:\n{totals}")


@main.command("verify-normalization")
def verify_normalization_cmd() -> None:
    """Compare the analogy tables with the imported records they came from.

    Every check reads the imported record itself, in SQL, without the
    normalization's own readers, and counts the exceptions it finds. Also
    prints what the tables hold, by dataset. Changes nothing.
    """
    with connect() as conn:
        report = verify_normalization(conn)

    for check in report.checks:
        click.echo(f"{'ok' if check.ok else 'PROBLEM':<8}{check.exceptions:>7,}  {check.name}")
    failed = [check for check in report.checks if not check.ok]
    click.echo(f"\n{len(report.checks)} checks; {len(report.checks) - len(failed)} found no exceptions, {len(failed)} found some.")

    click.echo("\nQuestions by dataset:")
    click.echo(_table(report.by_dataset, ["dataset", "files", "records", "questions", "choices", "designated_correct", "linked_to_a_mapping"]))
    click.echo("\nMappings between systems, by file:")
    click.echo(_table(report.mapping_files, ["dataset", "source", "records", "mappings", "correspondences", "questions_linked"]))
    click.echo("\nClassifications of questions, by scheme:")
    click.echo(_table(report.by_scheme, ["scheme", "dataset", "field", "from_source", "ours", "different_labels"]))
    click.echo("\nRelation labels and annotations, by vocabulary:")
    click.echo(_table(report.by_vocabulary, ["vocabulary", "labels", "documented", "used", "annotations", "of_bases",
                                             "of_choices", "of_expressions_alone"]))
    t = report.totals
    click.echo(
        f"\nBenchmark-question material: {t['questions']:,} questions, {t['choices']:,} choices, "
        f"{t['expressions_in_questions']:,} different expressions, {t['pairings_in_questions']:,} different pairings."
    )
    click.echo(
        f"The whole repository: {t['expressions']:,} expressions, {t['expression_terms']:,} expression terms, "
        f"{t['pairings']:,} pairings, {t['origins']:,} origins ({t['origins_from_records']:,} of them imported records), "
        f"{t['assertions']:,} assertions, {t['expression_origins']:,} expression origins, {t['derivations']:,} derivations, "
        f"{t['system_analogies']:,} mappings, {t['system_correspondences']:,} correspondences, "
        f"{t['system_analogy_questions']:,} links from questions to mappings."
    )
    click.echo(
        f"Source information: {t['classification_schemes']:,} classification schemes, "
        f"{t['question_classifications']:,} classifications of questions "
        f"({t['source_question_classifications']:,} of them supplied by sources), {t['relation_labels']:,} relation "
        f"labels, {t['relation_annotations']:,} relation annotations "
        f"({t['source_relation_annotations']:,} of them supplied by sources) with "
        f"{t['relation_annotation_terms']:,} terms."
    )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
