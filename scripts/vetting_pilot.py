"""Pilot of AI-assisted vetting of the analogy training corpus.

    python scripts/vetting_pilot.py sample    # draw the pilot sample and write the judge's batches
    python scripts/vetting_pilot.py report    # check the judgments that have come back and summarize them

The judgments themselves are made by a language model that is given config/vetting_judge_prompt_v1.md
and one batch file, and writes one results file. This program does not call a model.

Reads corpus v1 and changes nothing in it. Everything is written under
data/exports/training_corpus/vetting/pilot_v1/ (ignored by Git: it holds source text).
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "exports" / "training_corpus" / "v1"
OUT = ROOT / "data" / "exports" / "training_corpus" / "vetting" / "pilot_v1"
PROMPT = ROOT / "config" / "vetting_judge_prompt_v1.md"
SEED = "vetting-pilot-v1"

# How many examples of each (source, analogy form, task) the pilot draws: 200 in all.
CELLS = {
    ("AnalogyKB", "proportional", "recognition"): 30,
    ("AnalogyKB", "proportional", "completion"): 20,
    ("E-KAR", "proportional", "recognition"): 15,
    ("E-KAR", "proportional", "explanation"): 15,
    ("E-KAR", "multi-term", "recognition"): 15,
    ("E-KAR", "multi-term", "explanation"): 15,
    ("StoryAnalogy", "narrative", "recognition"): 25,
    ("StoryAnalogy", "narrative", "generation"): 25,
    ("ProPara-Logy", "scientific process", "recognition"): 20,
    ("ProPara-Logy", "scientific process", "explanation"): 20,
}
# Each pass judges all 200 examples once, in its own order, in batches of this size.
PASSES = {"a": 20, "b": 40, "c": 100, "d": 30}   # d: one judge takes three batches in turn

DISPOSITIONS = ("ACCEPT", "QUESTIONABLE", "REJECT")
FIELDS = {"id", "disposition", "analogy", "item", "knowledge", "defects", "notes", "reason"}
ALLOWED = {
    "disposition": set(DISPOSITIONS),
    "analogy": {"sound", "weak", "defective"},
    "item": {"adequate", "flawed"},
    "knowledge": {"sufficient", "unverified", "uncertain", "established"},
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list:
    return [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]


def write_jsonl(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def judge_view(example: dict) -> dict:
    """What the judge is shown: the example as the model sees it, and where its parts came from."""
    view = {
        "id": example["example_id"],
        "source": example["source"],
        "analogy_form": example["analogy_form"],
        "task": example["task"],
        "input": example["input"],
        "expected_output": example["output"],
        "answer_is": "the one right answer" if example["answer_kind"] == "unique" else "one acceptable answer among many",
        "answer_origin": example["answer_origin"],
    }
    if example.get("distractor_origin"):
        view["wrong_choices_origin"] = example["distractor_origin"]
    if example["source"] == "AnalogyKB":
        view["source_relations"] = {item["role"]: item["relation"] for item in example["source_items"]
                                    if item["role"] in ("base", "answer")}
    return view


def sample() -> None:
    examples = read_jsonl(CORPUS / "train.jsonl") + read_jsonl(CORPUS / "validation.jsonl")
    by_cell = defaultdict(list)
    for e in examples:
        by_cell[(e["source"], e["analogy_form"], e["task"])].append(e)
    chosen = []
    for cell, n in CELLS.items():
        pool = sorted(by_cell[cell], key=lambda e: e["example_id"])
        chosen += random.Random(f"{SEED}-{'-'.join(cell)}").sample(pool, n)
    write_jsonl(OUT / "sample.jsonl", [
        {"id": e["example_id"], "source": e["source"], "analogy_form": e["analogy_form"], "task": e["task"],
         "partition": e["partition"], "sha256_input_output": sha256_text(e["input"] + "\n" + e["output"])}
        for e in chosen])
    for name, size in PASSES.items():
        order = list(chosen)
        random.Random(f"{SEED}-pass-{name}").shuffle(order)
        for i in range(0, len(order), size):
            write_jsonl(OUT / "batches" / f"pass_{name}" / f"batch_{i // size + 1:02d}.jsonl",
                        [judge_view(e) for e in order[i:i + size]])
    (OUT / "pilot.json").write_text(json.dumps({
        "seed": SEED, "cells": {" / ".join(k): v for k, v in CELLS.items()}, "passes": PASSES,
        "corpus": {f: sha256_file(CORPUS / f) for f in ("train.jsonl", "validation.jsonl")},
        "judge_prompt": {"file": str(PROMPT.relative_to(ROOT)), "sha256": sha256_file(PROMPT)},
    }, indent=2) + "\n", encoding="utf-8")
    print(f"{len(chosen)} examples; batches written under {OUT / 'batches'}")


def load_pass(name: str, sample_ids: set) -> tuple:
    """The judgments of one pass by example id, and the problems found in its files."""
    judged, problems = {}, []
    for batch in sorted((OUT / "batches" / f"pass_{name}").glob("batch_*.jsonl")):
        want = [r["id"] for r in read_jsonl(batch)]
        result = OUT / "results" / f"pass_{name}" / batch.name
        if not result.exists():
            problems.append(f"{result.name}: missing")
            continue
        try:
            rows = read_jsonl(result)
        except json.JSONDecodeError as error:
            problems.append(f"{result.name}: not JSON Lines ({error})")
            continue
        got = [r.get("id") for r in rows]
        if sorted(got) != sorted(want):
            problems.append(f"{result.name}: {len(set(want) - set(got))} missing, {len(set(got) - set(want))} unexpected, "
                            f"{len(got) - len(set(got))} repeated")
        for r in rows:
            bad = [k for k, allowed in ALLOWED.items() if r.get(k) not in allowed]
            if set(r) != FIELDS or bad:
                problems.append(f"{result.name} {r.get('id')}: fields {sorted(set(r) ^ FIELDS)} values {bad}")
            if r.get("disposition") in ("QUESTIONABLE", "REJECT") and not str(r.get("reason", "")).strip():
                problems.append(f"{result.name} {r.get('id')}: no reason")
            if r.get("id") in sample_ids and r.get("disposition") in DISPOSITIONS:
                judged[r["id"]] = r
    return judged, problems


def kappa(pairs: list) -> float:
    n = len(pairs)
    if not n:
        return float("nan")
    agree = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[d] * right[d] for d in DISPOSITIONS) / n ** 2
    return (agree - chance) / (1 - chance) if chance < 1 else 1.0


def report() -> None:
    rows = read_jsonl(OUT / "sample.jsonl")
    ids = {r["id"] for r in rows}
    passes, lines = {}, []
    for name in PASSES:
        judged, problems = load_pass(name, ids)
        passes[name] = judged
        lines.append(f"pass {name} (batches of {PASSES[name]}): {len(judged)} of {len(ids)} judged; "
                     f"{len(problems)} problem(s)")
        lines += [f"    {p}" for p in problems[:20]]
    names = [n for n in PASSES if passes[n]]

    def table(title: str, key) -> None:
        lines.append(f"\n{title}")
        groups = sorted({key(r) for r in rows})
        for name in names:
            lines.append(f"  pass {name}")
            for g in groups + ["ALL"]:
                mine = [passes[name][r["id"]]["disposition"] for r in rows
                        if (g == "ALL" or key(r) == g) and r["id"] in passes[name]]
                c = Counter(mine)
                if mine:
                    lines.append(f"    {str(g):55s} n={len(mine):3d}  ACCEPT {c['ACCEPT']:3d} ({c['ACCEPT'] / len(mine):4.0%})  "
                                 f"QUESTIONABLE {c['QUESTIONABLE']:3d}  REJECT {c['REJECT']:3d}")

    table("By source", lambda r: r["source"])
    table("By analogy form", lambda r: r["analogy_form"])
    table("By task", lambda r: r["task"])
    table("By source, form and task", lambda r: f"{r['source']} / {r['analogy_form']} / {r['task']}")

    lines.append("\nAgreement between passes (same examples, same prompt, different order and batch size)")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            both = [r["id"] for r in rows if r["id"] in passes[a] and r["id"] in passes[b]]
            pairs = [(passes[a][x]["disposition"], passes[b][x]["disposition"]) for x in both]
            two = [(p == "ACCEPT", q == "ACCEPT") for p, q in pairs]
            lines.append(f"  {a} and {b}: n={len(pairs)}  same disposition {sum(p == q for p, q in pairs) / len(pairs):.1%} "
                         f"(kappa {kappa(pairs):.2f});  same accept-or-not {sum(p == q for p, q in two) / len(two):.1%};  "
                         f"ACCEPT against REJECT {sum({p, q} == {'ACCEPT', 'REJECT'} for p, q in pairs)}")
    if len(names) >= 2:
        everywhere = [r for r in rows if all(r["id"] in passes[n] for n in names)]
        patterns = Counter()
        by_source = defaultdict(Counter)
        merged = []
        for r in everywhere:
            got = [passes[n][r["id"]]["disposition"] for n in names]
            accepts = got.count("ACCEPT")
            kind = "all ACCEPT" if accepts == len(got) else "none ACCEPT" if accepts == 0 else "mixed"
            patterns[kind] += 1
            by_source[f"{r['source']} / {r['analogy_form']} / {r['task']}"][kind] += 1
            merged.append({**r, **{f"pass_{n}": passes[n][r["id"]] for n in names}, "pattern": kind})
        lines.append(f"\nAcross all {len(names)} passes, n={len(everywhere)}: " + ", ".join(f"{k} {v}" for k, v in sorted(patterns.items())))
        for g in sorted(by_source):
            c = by_source[g]
            lines.append(f"    {g:55s} all ACCEPT {c['all ACCEPT']:3d}  mixed {c['mixed']:3d}  none ACCEPT {c['none ACCEPT']:3d}")
        write_jsonl(OUT / "judgments_merged.jsonl", merged)

    lines.append("\nDefects named (all passes together)")
    defects = Counter(d for n in names for j in passes[n].values() for d in j.get("defects", []))
    lines.append("    " + ", ".join(f"{k} {v}" for k, v in defects.most_common()))
    notes = Counter(d for n in names for j in passes[n].values() for d in j.get("notes", []))
    lines.append("  Notes: " + ", ".join(f"{k} {v}" for k, v in notes.most_common()))
    text = "\n".join(lines) + "\n"
    (OUT / "report.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    {"sample": sample, "report": report}[sys.argv[1] if len(sys.argv) > 1 else ""]()
