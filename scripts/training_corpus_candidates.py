"""SUPERSEDED by scripts/build_training_corpus.py (see docs/training_corpus.md). Kept as a record.

PROVISIONAL. Candidate training examples from the four prospective sources.

This is a trial, made on 2026-12-04 to answer three questions before a corpus
is designed: what would an example of each kind look like, how long would it
be, and how much material survives the exclusions. It is not the corpus
builder, and what it writes is not a corpus. It reads the retained files and
writes two small files under data/exports/training_corpus_candidates/, which
Git ignores. It does not use the database.

    python scripts/training_corpus_candidates.py \
        ../results/analysis/eval_item_manifest/aeh_eval_items.jsonl \
        --tokenizer /path/to/flan-t5-large.tokenizer.json \
        --story-exclusions /path/to/rows_matching_benchmarks.txt /path/to/rows_of_the_authors_questions.txt \
        --story-groups /path/to/03_group_ids.tsv

Token counts need the "tokenizers" package and the FLAN-T5 tokenizer file.
Without --tokenizer, lengths are given in words.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import random
import re
import statistics
from pathlib import Path

csv.field_size_limit(2**31 - 1)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "exports" / "training_corpus_candidates"
SEED = 20261204
LETTERS = "ABCD"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]


# --------------------------------------------------------------------------
# What must not be trained on: every pairing of every AEH word question
# --------------------------------------------------------------------------


def benchmark_pairs(manifest: Path) -> tuple[set[tuple[str, ...]], set[tuple]]:
    """(every stem and every choice of every AEH word item, in both directions;
    every (stem, designated answer) pairing)."""
    sequences, questions = set(), set()
    for line in manifest.open(encoding="utf-8"):
        item = json.loads(line)
        if item["kind"] != "word":
            continue
        stem = tuple(norm(t) for t in item["stem"])
        options = [tuple(norm(t) for t in option) for option in item["options"]]
        for sequence in [stem, *options]:
            sequences.add(sequence)
            sequences.add(sequence[::-1])
        questions.add((stem, options[item["answer_no"] - 1]))
    return sequences, questions


# --------------------------------------------------------------------------
# AnalogyKB
# --------------------------------------------------------------------------


def analogykb_pairs(excluded: set) -> tuple[dict, dict, collections.Counter]:
    """Relation -> list of (a, b, value, locator), and the analogous relation pairs.

    A locator says where the item stands in the retained file: file, record
    (line) number, list field, position in the list. Kept here: two-term items
    of at most three words a term, with no term repeated, not a pairing of any
    AEH question; for Wikidata, at least a million page views.
    """
    counts: collections.Counter = collections.Counter()
    relations: dict[str, list] = {}

    def keep(name: str, a: str, b: str, value, locator: tuple, enough: bool) -> None:
        counts["listed"] += 1
        if norm(a) == norm(b) or max(len(a.split()), len(b.split())) > 3:
            counts["dropped: a term repeated, or a term of more than three words"] += 1
        elif (norm(a), norm(b)) in excluded:
            counts["dropped: a pairing of an AEH question"] += 1
        elif not enough:
            counts["dropped: below the page-view floor"] += 1
        else:
            relations.setdefault(name, []).append((a, b, value, locator))
            counts["kept"] += 1

    for record_no, record in enumerate(jsonl(RAW / "analogykb/Same_Relation_ConceptNet.json"), start=1):
        for item_no, ((a, b), weight) in enumerate(record["tuple"], start=1):
            keep("ConceptNet " + record["relation"], a, b, weight,
                 ("analogykb/Same_Relation_ConceptNet.json", record_no, "tuple", item_no), True)
    for record_no, record in enumerate(jsonl(RAW / "analogykb/Same_Relation_Wikidata.json"), start=1):
        for item_no, (a, b, views) in enumerate(record["tuple"], start=1):
            keep("Wikidata " + " ".join(record["relation"]), a, b, views,
                 ("analogykb/Same_Relation_Wikidata.json", record_no, "tuple", item_no), views >= 1_000_000)

    analogous: dict[tuple[str, str], tuple[list, list]] = {}
    for record_no, record in enumerate(jsonl(RAW / "analogykb/Analogous_Relation_Wikidata.json"), start=1):
        if "relation1" not in record:
            continue  # the 20 records of term triples are left for later
        sides = []
        for field in ("tuple_r1", "tuple_r2"):
            side = []
            for item_no, ((a, b), views) in enumerate(record[field], start=1):
                if (views >= 1_000_000 and norm(a) != norm(b) and max(len(a.split()), len(b.split())) <= 3
                        and (norm(a), norm(b)) not in excluded):
                    side.append((a, b, views, ("analogykb/Analogous_Relation_Wikidata.json", record_no, field, item_no)))
            sides.append(side)
        analogous[(" ".join(record["relation1"]), " ".join(record["relation2"]))] = (sides[0], sides[1])
    return relations, analogous, counts


def analogykb_examples(relations: dict, analogous: dict, rng: random.Random, per_relation: int) -> list[dict]:
    examples = []
    names = sorted(name for name, pairs in relations.items() if len(pairs) >= 20)

    def question(base, answer, relation_note: str, distractor_pool: list[str], group: str) -> None:
        a, b, _, base_at = base
        c, d, _, answer_at = answer
        provenance = {"dataset": "AnalogyKB", "base_item": base_at, "answer_item": answer_at, "relation": relation_note}
        if len(examples) % 2 == 0:
            examples.append({
                "task": "proportional completion", "source_group": group,
                "input": f"Complete the analogy: {a} is to {b} as {c} is to",
                "output": d,
                "provenance": provenance,
                "transformations": "two items of one source relation list joined as base and answer; the last term left for the model to supply",
            })
            return
        distractors = []
        while len(distractors) < 3:
            other = rng.choice(distractor_pool)
            x, y, _, at = rng.choice(relations[other])
            if norm(x) not in {norm(c), norm(d)} and norm(y) not in {norm(c), norm(d)}:
                distractors.append((x, y, other, at))
        options = [(c, d, None, answer_at), *distractors]
        rng.shuffle(options)
        examples.append({
            "task": "proportional recognition", "source_group": group,
            "input": f"Which pair completes the analogy?\n{a} is to {b} as\n"
                     + "\n".join(f"{LETTERS[i]}. {x} is to {y}" for i, (x, y, _, _) in enumerate(options)),
            "output": f"{c} is to {d}",
            "provenance": {**provenance, "constructed_distractor_items": [o[3] for o in options if o[2] is not None],
                           "constructed_distractor_relations": [o[2] for o in options if o[2] is not None]},
            "transformations": "as for completion; three further items, each from a different source relation that the source "
                               "does not name as analogous to the base relation, added by us as candidates and shuffled with the answer",
        })

    analogous_names = {name for pair in analogous for name in pair}
    for name in names:
        pairs = relations[name][:]
        rng.shuffle(pairs)
        pool = [n for n in names if n != name and n.split()[0] == name.split()[0]
                and " ".join(n.split()[1:]) not in analogous_names]
        for base, answer in list(zip(pairs[0::2], pairs[1::2]))[:per_relation]:
            question(base, answer, name, pool, "AnalogyKB " + name)
    wikidata_pool = [n for n in names if n.startswith("Wikidata ") and " ".join(n.split()[1:]) not in analogous_names]
    for (r1, r2), (side1, side2) in sorted(analogous.items()):
        side1, side2 = side1[:], side2[:]
        rng.shuffle(side1)
        rng.shuffle(side2)
        for base, answer in list(zip(side1, side2))[:per_relation]:
            question(base, answer, f"{r1} ~ {r2} (named analogous by the source)", wikidata_pool,
                     f"AnalogyKB analogous {r1} ~ {r2}")
    return examples


# --------------------------------------------------------------------------
# E-KAR, training split
# --------------------------------------------------------------------------


def ekar_examples(excluded_questions: set, rng: random.Random) -> tuple[list[dict], collections.Counter]:
    counts: collections.Counter = collections.Counter()
    held_out_stems = {norm(r["question"]) for f in ("validation.json", "test.json") for r in jsonl(RAW / "ekar_english" / f)}
    examples = []
    for record_no, r in enumerate(jsonl(RAW / "ekar_english/train.json"), start=1):
        counts["records"] += 1
        texts, answer = r["choices"]["text"], r["choices"]["label"].index(r["answerKey"])
        stem = tuple(norm(t) for t in r["question"].split(":"))
        if norm(r["question"]) in held_out_stems:
            counts["dropped: same question stem as an E-KAR validation or test question"] += 1
            continue
        if (stem, tuple(norm(t) for t in texts[answer].split(":"))) in excluded_questions:
            counts["dropped: stem and answer of an AEH question"] += 1
            continue
        said = lambda text: " is to ".join(t.strip() for t in text.split(":"))
        provenance = {"dataset": "E-KAR", "file": "ekar_english/train.json", "record_no": record_no, "original_record_id": r["id"]}
        examples.append({
            "task": "proportional recognition", "source_group": "E-KAR " + r["id"],
            "input": f"Which choice completes the analogy?\n{said(r['question'])} as\n"
                     + "\n".join(f"{LETTERS[i]}. {said(t)}" for i, t in enumerate(texts)),
            "output": said(texts[answer]),
            "provenance": provenance,
            "transformations": "terms divided at ':' and written with 'is to'; the source's choices in the source's order; "
                               "the answer written out in place of its letter",
        })
        if rng.random() < 0.5 and r["explanation"][0] and r["explanation"][answer + 1]:
            examples.append({
                "task": "relational explanation", "source_group": "E-KAR " + r["id"],
                "input": f"Explain the analogy: {said(r['question'])} as {said(texts[answer])}.",
                "output": f"{r['explanation'][0].strip()} {r['explanation'][answer + 1].strip()}",
                "provenance": provenance,
                "transformations": "the source's explanation of the question followed by its explanation of the designated answer",
            })
        counts["kept"] += 1
    return examples, counts


# --------------------------------------------------------------------------
# StoryAnalogy
# --------------------------------------------------------------------------


def story_examples(exclusion_files: list[Path], groups_file: Path | None, rng: random.Random) -> tuple[list[dict], collections.Counter]:
    counts: collections.Counter = collections.Counter()
    path = RAW / "story_analogy/huggingface_JoeyCheng_story_analogy/StoryAnalogy.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    excluded_rows = {int(line) for f in exclusion_files for line in f.read_text().split()}
    group_of = {}
    if groups_file:
        for line in list(csv.DictReader(groups_file.open(encoding="utf-8"), delimiter="\t")):
            group_of[int(line["row"])] = line["group_text_or_sentence"]
    kept = []
    for row_no, row in enumerate(rows):
        counts["rows"] += 1
        relation, entity = float(row["relation"]), float(row["entity"])
        if row["domain"] == "wordanalogy":
            counts["dropped: made from SAT, U2, U4 and SCAN questions (domain wordanalogy)"] += 1
        elif row_no in excluded_rows:
            counts["dropped: matches an AEH question, or shares a story with the authors' 360 questions"] += 1
        elif not (relation >= 2.0 and entity < 2.0):
            counts["dropped: relational similarity under 2.0, or entity similarity 2.0 or more"] += 1
        else:
            kept.append((row_no, row))
            counts["kept"] += 1
    by_domain = collections.defaultdict(list)
    for row_no, row in kept:
        by_domain[row["domain"]].append((row_no, row))
    examples = []
    for n, (row_no, row) in enumerate(kept):
        group = "StoryAnalogy " + group_of.get(row_no, f"row {row_no}")
        provenance = {"dataset": "StoryAnalogy", "file": "story_analogy/huggingface_JoeyCheng_story_analogy/StoryAnalogy.csv",
                      "record_no": row_no + 1, "domain": row["domain"], "entity": row["entity"], "relation": row["relation"]}
        if n % 2 == 0:
            examples.append({
                "task": "narrative completion", "source_group": group,
                "input": f"Write a short story that is analogous to this one.\nStory: {row['s1']}",
                "output": row["s2"],
                "provenance": provenance,
                "transformations": "the pair's first story given, its second to be written",
            })
            continue
        others = []
        while len(others) < 3:
            other_no, other = rng.choice(by_domain[row["domain"]])
            if other_no != row_no and group_of.get(other_no) != group_of.get(row_no, -1):
                others.append((other["s2"], other_no))
        options = [(row["s2"], None), *others]
        rng.shuffle(options)
        examples.append({
            "task": "narrative recognition", "source_group": group,
            "input": f"Story: {row['s1']}\nWhich of these stories is most analogous to it?\n"
                     + "\n".join(f"{LETTERS[i]}. {text}" for i, (text, _) in enumerate(options)),
            "output": row["s2"],
            "provenance": {**provenance, "constructed_distractor_records": [no + 1 for _, no in options if no is not None]},
            "transformations": "the pair's second story shuffled with the second stories of three other pairs of the same domain, "
                               "added by us as candidates",
        })
    return examples, counts


# --------------------------------------------------------------------------
# ProPara-Logy (ParallelPARC)
# --------------------------------------------------------------------------


def process_examples(rng: random.Random) -> tuple[list[dict], collections.Counter]:
    counts: collections.Counter = collections.Counter()
    base = RAW / "parallelparc/github_orensul_ParallelPARC/datasets"
    examples = []
    for label, name in (("silver", "silver_training_set/silver_set_analogies_w_challenging_distractors_w_random.csv"),
                        ("gold", "gold_test_set/gold_set_analogies_w_challenging_distractors_w_randoms.csv")):
        for record_no, row in enumerate(csv.DictReader((base / name).open(encoding="utf-8", newline="")), start=1):
            counts[label + " records"] += 1
            options = [("target_paragraph", row["target_paragraph"]), ("distractor_target_paragraph", row["distractor_target_paragraph"]),
                       ("random_target_paragraph", row["random_target_paragraph"])]
            options = [(field, " ".join(text.split())) for field, text in options if text.strip()]
            rng.shuffle(options)
            provenance = {"dataset": "ProPara-Logy", "file": "parallelparc/github_orensul_ParallelPARC/datasets/" + name,
                          "record_no": record_no, "sample_id": row["sample_id"], "set": label,
                          "option_fields": [field for field, _ in options]}
            examples.append({
                "task": "process recognition", "source_group": "ProPara " + row["source_id"],
                "input": f"Process: {' '.join(row['source_paragraph'].split())}\nWhich of these processes is most analogous to it?\n"
                         + "\n".join(f"{LETTERS[i]}. {text}" for i, (_, text) in enumerate(options)),
                "output": LETTERS[[field for field, _ in options].index("target_paragraph")],
                "provenance": provenance,
                "transformations": "the source's analogous paragraph shuffled with the source's own distractor and random paragraphs; "
                                   "line breaks made spaces; the answer given as a letter because the paragraphs are long",
            })
            examples.append({
                "task": "relational explanation", "source_group": "ProPara " + row["source_id"],
                "input": f"Process 1: {' '.join(row['source_paragraph'].split())}\nProcess 2: {' '.join(row['target_paragraph'].split())}\n"
                         "Which relations of process 1 correspond to which relations of process 2?",
                "output": " ".join(row["relations"].split()),
                "provenance": provenance,
                "transformations": "the source's two analogous paragraphs given; its list of corresponding relations to be written",
            })
    return examples, counts


# --------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--tokenizer", type=Path)
    parser.add_argument("--story-exclusions", type=Path, nargs="*", default=[])
    parser.add_argument("--story-groups", type=Path)
    parser.add_argument("--per-relation", type=int, default=12)
    args = parser.parse_args()

    rng = random.Random(SEED)
    sequences, questions = benchmark_pairs(args.manifest)
    relations, analogous, kb_counts = analogykb_pairs(sequences)
    kb = analogykb_examples(relations, analogous, rng, args.per_relation)
    ekar, ekar_counts = ekar_examples(questions, rng)
    story, story_counts = story_examples(args.story_exclusions, args.story_groups, rng)
    process, process_counts = process_examples(rng)

    count = len
    if args.tokenizer:
        from tokenizers import Tokenizer
        tokenizer = Tokenizer.from_file(str(args.tokenizer))
        count = lambda text: len(tokenizer.encode(text).ids)  # includes the end-of-sequence token
    unit = "FLAN-T5 tokens" if args.tokenizer else "characters"

    def quantiles(values: list[int]) -> str:
        values = sorted(values)
        at = lambda p: values[min(len(values) - 1, int(p * len(values)))]
        return f"median {at(.5)}, 90% {at(.9)}, 99% {at(.99)}, longest {values[-1]}"

    summary = {"seed": SEED, "length_unit": unit,
               "AnalogyKB items": dict(kb_counts), "E-KAR train": dict(ekar_counts),
               "StoryAnalogy": dict(story_counts), "ProPara-Logy": dict(process_counts),
               "AnalogyKB relations with 20 or more kept items": sum(1 for p in relations.values() if len(p) >= 20),
               "AnalogyKB analogous relation pairs with kept items on both sides": sum(1 for a, b in analogous.values() if a and b),
               "by source and task": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    samples = []
    for source, examples in (("AnalogyKB", kb), ("E-KAR", ekar), ("StoryAnalogy", story), ("ProPara-Logy", process)):
        by_task = collections.defaultdict(list)
        for example in examples:
            by_task[example["task"]].append(example)
        for task, group in sorted(by_task.items()):
            inputs, outputs = [count(e["input"]) for e in group], [count(e["output"]) for e in group]
            summary["by source and task"][f"{source}: {task}"] = {
                "examples": len(group), "source groups": len({e["source_group"] for e in group}),
                "input length": quantiles(inputs), "output length": quantiles(outputs),
                "inputs over 512": sum(n > 512 for n in inputs), "mean input": round(statistics.mean(inputs), 1),
                "mean output": round(statistics.mean(outputs), 1),
            }
            for example in random.Random(SEED).sample(group, 3):
                samples.append({"source": source, **example})
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    with (OUT / "sample_examples.jsonl").open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
