"""Match the items an evaluation harness scores with the normalized questions they come from.

    .venv/bin/python scripts/aeh_item_correspondence.py MANIFEST [--out-dir DIR]

MANIFEST is an ordinary JSON Lines file written by the harness (AEH writes one
with scripts/analysis/eval_item_manifest/export_eval_item_manifest.py). This
script imports nothing from the harness, and the harness needs nothing from
analogy_gold: the file is the only thing they share. Each line must have:

    aeh_item_id, benchmark, subset, split, kind ("word" or a text kind),
    in_principal_evaluation, use,
    source_file_sha256, source_record_no, source_record_id (or null),
    stem, options, answer_no (counting from 1), transformations (a list)

How an item is matched. By the checksum of its source file, which must be the
checksum of an imported file (tbl_import_file.sha256), and its record number
there. Names of files and datasets play no part. Exactly one normalized
question comes from one imported record, so a match is unique or absent.

How a match is then checked. The question's base, its choices in order and its
designated answer are compared with the item's stem, options and answer:

    identical                     every text and position is the same
    identical after <reason>      the same once the named differences are
                                  allowed for; only these are allowed for:
                                    - whitespace around a term or text
                                    - choices that are blank in the source and
                                      left out by the harness
    DIFFERENT                     anything else; the first difference is given
    UNMATCHED                     no imported file or no question for the item

It reads the database named by ANALOGY_GOLD_DATABASE_URL (or .env) and changes
nothing there. It writes three files in DIR (default
data/exports/aeh_item_correspondence, which Git ignores):

    aeh_item_correspondence.tsv            one line per item, identifiers only
    aeh_item_correspondence_content.jsonl  the same with the texts on both sides
    summary.json                           counts, checksums, and when it was made

The identifiers analogy_question_id, import_record_id and the like are those of
this database. The lasting identity of a question is its file's checksum and
its record number, which are in every line.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from analogy_gold.db.connection import connect

COLUMNS = [
    "aeh_item_id", "benchmark", "subset", "split", "in_principal_evaluation", "use",
    "dataset_name", "stored_path", "record_no", "original_record_id", "import_record_id",
    "analogy_question_id", "base_expression_id",
    "aeh_option_count", "source_choice_count", "aeh_answer_no", "source_designated_choice_no",
    "designated_question_choice_id", "designated_target_expression_id",
    "match_status", "aeh_transformations", "source_file_sha256",
]


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_questions(cur) -> dict[tuple[str, int], list[dict]]:
    """(file checksum, record number) -> the questions normalized from that record."""
    cur.execute(
        """
        SELECT f.sha256, r.record_no, r.original_record_id, r.import_record_id, f.stored_path,
               d.name AS dataset_name, q.analogy_question_id, q.base_expression_id,
               e.content AS base_content,
               (SELECT array_agg(t.term ORDER BY t.term_no) FROM tbl_expression_term t
                 WHERE t.expression_id = e.expression_id) AS base_terms
        FROM tbl_analogy_question q
        JOIN tbl_provenance p ON p.provenance_id = q.provenance_id
        JOIN tbl_import_record r ON r.import_record_id = p.import_record_id
        JOIN tbl_import_file f ON f.import_file_id = r.import_file_id
        JOIN tbl_import_dataset d ON d.import_dataset_id = f.import_dataset_id
        JOIN tbl_expression e ON e.expression_id = q.base_expression_id
        """
    )
    questions = {row["analogy_question_id"]: {**row, "choices": []} for row in cur.fetchall()}
    cur.execute(
        """
        SELECT c.analogy_question_id, c.question_choice_id, c.choice_no, c.choice_label,
               c.is_designated_correct, b.target_expression_id, e.content AS target_content,
               (SELECT array_agg(t.term ORDER BY t.term_no) FROM tbl_expression_term t
                 WHERE t.expression_id = e.expression_id) AS target_terms
        FROM tbl_question_choice c
        JOIN tbl_base_target b ON b.base_target_id = c.base_target_id
        JOIN tbl_expression e ON e.expression_id = b.target_expression_id
        ORDER BY c.analogy_question_id, c.choice_no
        """
    )
    for row in cur.fetchall():
        questions[row["analogy_question_id"]]["choices"].append(row)
    by_place: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for q in questions.values():
        by_place[(q["sha256"], q["record_no"])].append(q)
    return by_place


def source_form(kind: str, content: str, terms: list[str] | None):
    """A stored expression in the form the harness holds it: a list of terms for
    a word item, the whole text otherwise."""
    if kind == "word":
        return list(terms) if terms else [content]
    return content


def same(a, b) -> str | None:
    """'' if identical, 'whitespace' if identical once whitespace around each
    term or text is removed, None if different."""
    if a == b:
        return ""
    strip = (lambda x: [t.strip() for t in x]) if isinstance(a, list) and isinstance(b, list) else None
    if strip:
        return "whitespace" if strip(a) == strip(b) else None
    if isinstance(a, str) and isinstance(b, str):
        return "whitespace" if a.strip() == b.strip() else None
    return None


def compare(item: dict, q: dict) -> tuple[str, dict]:
    kind = item["kind"]
    allowed: set[str] = set()
    base = source_form(kind, q["base_content"], q["base_terms"])
    stem = item["stem"]
    verdict = same(stem, base)
    if verdict is None:
        return f"DIFFERENT: base {base!r} against stem {stem!r}", {}
    if verdict:
        allowed.add("whitespace around a term or text")

    choices = q["choices"]
    kept = choices
    if len(item["options"]) != len(choices):
        kept = [c for c in choices if c["target_content"].strip()]
        if len(kept) != len(item["options"]):
            return f"DIFFERENT: {len(choices)} choices against {len(item['options'])} options", {}
        allowed.add(f"{len(choices) - len(kept)} blank choice(s) left out by the harness")
    for n, (option, c) in enumerate(zip(item["options"], kept), start=1):
        verdict = same(option, source_form(kind, c["target_content"], c["target_terms"]))
        if verdict is None:
            return f"DIFFERENT: choice {c['choice_no']} {c['target_content']!r} against option {n} {option!r}", {}
        if verdict:
            allowed.add("whitespace around a term or text")

    designated = [c for c in choices if c["is_designated_correct"]]
    answer = kept[item["answer_no"] - 1]
    if len(designated) != 1 or designated[0]["question_choice_id"] != answer["question_choice_id"]:
        return (f"DIFFERENT: designated choice(s) {[c['choice_no'] for c in designated]} "
                f"against the harness's answer, choice {answer['choice_no']}"), {}
    status = "identical" if not allowed else "identical after " + "; ".join(sorted(allowed))
    return status, {"designated": designated[0]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("data/exports/aeh_item_correspondence"))
    args = ap.parse_args()

    items = [json.loads(line) for line in args.manifest.open(encoding="utf-8") if line.strip()]
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SET default_transaction_read_only = on")
        by_place = load_questions(cur)
        cur.execute("SELECT max(version) AS latest FROM tbl_schema_migrations")
        latest_migration = cur.fetchone()["latest"]
        cur.execute("SELECT count(*) AS n FROM tbl_analogy_question")
        question_count = cur.fetchone()["n"]

    rows, content = [], []
    matched_questions: Counter = Counter()
    for item in items:
        row = {c: "" for c in COLUMNS}
        row.update({k: item[k] for k in ("aeh_item_id", "benchmark", "subset", "split", "use", "source_file_sha256")})
        row["in_principal_evaluation"] = "yes" if item["in_principal_evaluation"] else "no"
        row["record_no"] = item["source_record_no"]
        row["aeh_option_count"] = len(item["options"])
        row["aeh_answer_no"] = item["answer_no"]
        row["aeh_transformations"] = "; ".join(item["transformations"])
        found = by_place.get((item["source_file_sha256"], item["source_record_no"]), [])
        detail = {"aeh_item_id": item["aeh_item_id"], "aeh_stem": item["stem"], "aeh_options": item["options"],
                  "aeh_answer_no": item["answer_no"]}
        if len(found) != 1:
            row["match_status"] = "UNMATCHED: no question from that record" if not found else \
                f"AMBIGUOUS: {len(found)} questions from that record"
        else:
            q = found[0]
            matched_questions[q["analogy_question_id"]] += 1
            status, extra = compare(item, q)
            if item["source_record_id"] is not None and str(item["source_record_id"]) != str(q["original_record_id"]):
                status = (f"DIFFERENT: source identifier {q['original_record_id']!r} "
                          f"against the harness's {item['source_record_id']!r}")
            designated = extra.get("designated") or next((c for c in q["choices"] if c["is_designated_correct"]), None)
            row.update({
                "dataset_name": q["dataset_name"], "stored_path": q["stored_path"],
                "original_record_id": q["original_record_id"] or "", "import_record_id": q["import_record_id"],
                "analogy_question_id": q["analogy_question_id"], "base_expression_id": q["base_expression_id"],
                "source_choice_count": len(q["choices"]),
                "source_designated_choice_no": designated["choice_no"] if designated else "",
                "designated_question_choice_id": designated["question_choice_id"] if designated else "",
                "designated_target_expression_id": designated["target_expression_id"] if designated else "",
                "match_status": status,
            })
            detail.update({
                "analogy_question_id": q["analogy_question_id"], "dataset_name": q["dataset_name"],
                "stored_path": q["stored_path"], "record_no": q["record_no"],
                "original_record_id": q["original_record_id"],
                "base_expression": q["base_content"],
                "candidate_targets": [c["target_content"] for c in q["choices"]],
                "designated_choice_no": designated["choice_no"] if designated else None,
                "designated_target": designated["target_content"] if designated else None,
                "match_status": status, "aeh_transformations": item["transformations"],
            })
        rows.append(row)
        content.append(detail)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    tsv, jsonl = args.out_dir / "aeh_item_correspondence.tsv", args.out_dir / "aeh_item_correspondence_content.jsonl"
    with tsv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with jsonl.open("w", encoding="utf-8") as fh:
        for d in content:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")

    def short(status: str) -> str:
        return status.split(":")[0] if status.split(":")[0] in ("DIFFERENT", "UNMATCHED", "AMBIGUOUS") else status

    by_status = Counter((r["benchmark"] if r["subset"] != "full" else "analobench-full", r["split"],
                         r["in_principal_evaluation"], short(r["match_status"])) for r in rows)
    principal = [r for r in rows if r["in_principal_evaluation"] == "yes"]
    problems = [r for r in rows if short(r["match_status"]) in ("DIFFERENT", "UNMATCHED", "AMBIGUOUS")]
    unused_by_file = Counter((q["dataset_name"], q["stored_path"]) for found in by_place.values() for q in found
                             if q["analogy_question_id"] not in matched_questions)
    summary = {
        "made_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "manifest": {"path": str(args.manifest), "sha256": sha256_of(args.manifest), "items": len(items)},
        "database": {"latest_migration": latest_migration, "questions": question_count},
        "items_in_principal_evaluation": len(principal),
        "principal_items_matched_to_one_question": sum(1 for r in principal if r["analogy_question_id"] != ""),
        "items_matched_to_one_question": sum(1 for r in rows if r["analogy_question_id"] != ""),
        "questions_matched_by_more_than_one_item": sum(1 for c in matched_questions.values() if c > 1),
        "questions_matched_by_no_item": question_count - len(matched_questions),
        # Not a fault: these are questions the harness does not score (E-KAR's training file, for one).
        "questions_matched_by_no_item_by_file": [
            {"dataset_name": d, "stored_path": p, "questions": n} for (d, p), n in sorted(unused_by_file.items())],
        "unmatched_ambiguous_or_different": [
            {"aeh_item_id": r["aeh_item_id"], "match_status": r["match_status"]} for r in problems],
        "counts": [{"benchmark": b, "split": s, "in_principal_evaluation": p, "match_status": m, "items": n}
                   for (b, s, p, m), n in sorted(by_status.items())],
        "outputs": {tsv.name: sha256_of(tsv), jsonl.name: sha256_of(jsonl)},
    }
    (args.out_dir / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"{len(items):,} items read; {summary['items_matched_to_one_question']:,} matched to exactly one question; "
          f"{question_count:,} questions in the database, {summary['questions_matched_by_no_item']:,} matched by no item, "
          f"{summary['questions_matched_by_more_than_one_item']:,} by more than one.")
    print(f"principal evaluation: {len(principal):,} items, "
          f"{summary['principal_items_matched_to_one_question']:,} matched to exactly one question.")
    for (b, s, p, m), n in sorted(by_status.items()):
        print(f"  {b:16} {s:11} {'principal' if p == 'yes' else '':10} {n:>6,}  {m}")
    for (d, p), n in sorted(unused_by_file.items()):
        print(f"  questions that no item uses (not scored by the harness): {n:,} from {d} {p}")
    for r in problems:
        print(f"  {r['aeh_item_id']}: {r['match_status'][:300]}")
    print(f"written to {args.out_dir}/")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
