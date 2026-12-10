"""Calibration of an API judge against the judgments already made by Claude Fable 5.2 (2026-12-04).

    python3 scripts/calibrate_api_judge.py sample    # draw the examples; writes ids files for `vet_training_corpus.py jobs`
    python3 scripts/calibrate_api_judge.py report    # the statistics, from judgments.jsonl and api_usage.jsonl

The examples (400):

- the 90 of the side-check sample, each judged twice by Fable under judge prompt 2 (passes check1 and check2);
  12 of them also have a first-pass judgment, and are counted here and nowhere else;
- 310 of the other 1,068 candidates with a first-pass judgment: all 40 rejected, 90 of the 175 questionable and
  180 of the 853 accepted, spread over the eight source-and-task cells.

Because questionable and rejected examples are drawn far more often than accepted ones, every figure that is
meant to describe the candidates at large is weighted: an example of the 310 stands for N/n candidates of its
disposition and cell, and each of the 12 stands for itself. The weighted examples add up to the 1,080
candidates of the first pass. The other 78 side-check examples have no first-pass judgment and take no part
in those figures.

A calibration pass is named cal_*; it is a side pass and decides nothing. The judge sees the batch file and
the judge prompt only (scripts/judge_with_api.py); the Fable judgments are read here, afterwards.

Files: the sample is written to data/exports/training_corpus/vetting/v2/calibration/ and, with the statistics,
to docs/training_corpus/v2/api_judge_calibration/ (ids, strata and numbers only; no source text).
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import Counter, defaultdict

from vet_training_corpus import DOCS, WORK, candidates, jobs_log, read_jsonl, seconds_of, write_jsonl

SEED = "api-judge-calibration-2026-12-04"
CAL = WORK / "calibration"
OUT = DOCS / "api_judge_calibration"
QUESTIONABLE_DRAWN, ACCEPT_DRAWN, ACCEPT_FLOOR = 90, 180, 12
D = ("ACCEPT", "QUESTIONABLE", "REJECT")


def cell(e: dict) -> str:
    return f"{e['source']} | {e['task']}"


def share_out(sizes: dict, total: int, floor: int) -> dict:
    """`total` places over the cells in proportion to their sizes, at least `floor` each (or the whole cell)."""
    given = {k: min(floor, n) for k, n in sizes.items()}
    left = total - sum(given.values())
    room = {k: sizes[k] - given[k] for k in sizes}
    exact = {k: left * room[k] / sum(room.values()) for k in sizes}
    for k in sizes:
        given[k] += int(exact[k])
    for k in sorted(sizes, key=lambda k: (-(exact[k] - int(exact[k])), k))[:total - sum(given.values())]:
        given[k] += 1
    return given


def by_pass() -> dict:
    found = defaultdict(dict)
    for j in read_jsonl(WORK / "judgments.jsonl"):
        found[j["pass"]][j["id"]] = j
    return found


def sample() -> None:
    if (CAL / "sample.jsonl").exists():
        raise SystemExit("the sample has been drawn already")
    pool, judged = candidates(), by_pass()
    first, check1, check2 = judged["first"], judged["check1"], judged["check2"]
    side = [r["id"] for r in read_jsonl(WORK / "check_sample.jsonl")]
    assert len(set(side)) == 90 and all(i in check1 and i in check2 for i in side)
    rows = [{"id": i, "stratum": "side_check", "cell": cell(pool[i]), "form": pool[i]["analogy_form"],
             "weight": 1.0 if i in first else None} for i in side]
    strata = defaultdict(list)
    for i in sorted(first):
        if i not in set(side):
            strata[(first[i]["disposition"], cell(pool[i]))].append(i)
    drawn = {}
    for disposition, total, floor in (("REJECT", None, 0), ("QUESTIONABLE", QUESTIONABLE_DRAWN, 2), ("ACCEPT", ACCEPT_DRAWN, ACCEPT_FLOOR)):
        sizes = {c: len(ids) for (d, c), ids in strata.items() if d == disposition}
        drawn.update({(disposition, c): n for c, n in (sizes if total is None else share_out(sizes, total, floor)).items()})
    for key in sorted(strata):
        ids = sorted(strata[key])
        random.Random(f"{SEED}|{key}").shuffle(ids)
        rows += [{"id": i, "stratum": "first_pass", "cell": key[1], "form": pool[i]["analogy_form"],
                  "weight": len(ids) / drawn[key]} for i in ids[:drawn[key]]]
    assert len({r["id"] for r in rows}) == len(rows) == 400
    assert abs(sum(r["weight"] for r in rows if r["weight"]) - len(first)) < 1e-6

    # The 100 judged one to a request as well: 30 of the side-check sample (10 on which the two Fable checks
    # differ, 10 they both accept, 10 they both do not) and 70 of the first-pass sample (15 rejected,
    # 25 questionable, 30 accepted).
    def kind(r: dict) -> str:
        if r["stratum"] == "first_pass":
            return "first " + first[r["id"]]["disposition"]
        a, b = check1[r["id"]]["disposition"], check2[r["id"]]["disposition"]
        return "side differ" if a != b else "side accept" if a == "ACCEPT" else "side not accepted"
    want = {"side differ": 10, "side accept": 10, "side not accepted": 10,
            "first REJECT": 15, "first QUESTIONABLE": 25, "first ACCEPT": 30}
    groups = defaultdict(list)
    for r in rows:
        groups[kind(r)].append(r)
    for name, n in want.items():
        members = sorted(groups[name], key=lambda r: r["id"])
        random.Random(f"{SEED}|individual|{name}").shuffle(members)
        for r in members[:n]:
            r["individual"] = True
    for r in rows:
        r.setdefault("individual", False)
    assert sum(r["individual"] for r in rows) == 100
    for folder in (CAL, OUT):
        write_jsonl(folder / "sample.jsonl", rows)
    write_jsonl(CAL / "ids_all.jsonl", [{"id": r["id"]} for r in rows])
    write_jsonl(CAL / "ids_individual.jsonl", [{"id": r["id"]} for r in rows if r["individual"]])
    print("drawn:", dict(Counter(kind(r) for r in rows)))
    print("judged one to a request as well:", dict(Counter(kind(r) for r in rows if r["individual"])))
    print("first-pass sample by cell:", dict(Counter((first[r["id"]]["disposition"][0], r["cell"]) for r in rows if r["stratum"] == "first_pass")))


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------


def acc(d: str) -> bool:
    return d == "ACCEPT"


def pct(x: float | None) -> str:
    return "" if x is None else f"{100 * x:.1f}%"


def ratio(n: float, d: float) -> float | None:
    return n / d if d else None


def kappa(pairs: list) -> float | None:
    """Cohen's kappa over (weight, a, b)."""
    total = sum(w for w, _, _ in pairs)
    if not total:
        return None
    agree = sum(w for w, a, b in pairs if a == b) / total
    pa, pb = Counter(), Counter()
    for w, a, b in pairs:
        pa[a] += w / total
        pb[b] += w / total
    chance = sum(pa[k] * pb[k] for k in pa)
    return (agree - chance) / (1 - chance) if chance < 1 else None


def table(head: list, rows: list) -> list:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def report() -> None:
    pool, judged = candidates(), by_pass()
    rows = read_jsonl(CAL / "sample.jsonl")
    first, check1, check2 = judged["first"], judged["check1"], judged["check2"]
    arms = {}
    for job in jobs_log():
        if job["pass"].startswith("cal_") and judged.get(job["pass"]):
            arms[job["pass"]] = {**job["judge"], "batch_size": job["batch_size"]}
    usage = [u for u in read_jsonl(WORK / "api_usage.jsonl") if u["pass"] in arms or u["pass"].startswith("cal_")]
    out, stats = ["# API judge calibration: tables", "",
                  "Written by `scripts/calibrate_api_judge.py report`. \"Fable\" is Claude Fable 5.2 under judge prompt 2. "
                  "\"Accepts\" means the disposition ACCEPT; QUESTIONABLE and REJECT are both \"does not accept\", "
                  "since only accepted examples enter the corpus. Weighted figures describe the 1,080 candidates of "
                  "the first pass (see the sample notes in the program).", ""], {"arms": arms}

    fp = [r for r in rows if r["weight"]]                   # stands for the first-pass candidates
    side = [r for r in rows if r["stratum"] == "side_check"]

    # 1. Usage
    out += ["## 1. Requests, tokens, latency and cost", ""]
    use_rows = []
    for name in sorted({u["pass"] for u in usage}):
        g = [u for u in usage if u["pass"] == name]
        ok = [u for u in g if u["status"] == "ok"]
        lat = sorted(u["latency_s"] for u in ok) or [0.0]
        n = sum(u["examples"] for u in ok)
        tot = lambda k: sum(u.get(k) or 0 for u in g)  # noqa: E731
        s = {"pass": name, "model": g[0]["model_requested"], "model_returned": sorted({u.get("model_returned") for u in ok if u.get("model_returned")}),
             "effort": g[0]["reasoning_effort"], "examples_per_request": max(u["examples"] for u in g),
             "requests": len(g), "failed_attempts": len(g) - len(ok), "retries": sum(u["attempt"] > 1 for u in g),
             "examples": n, "input_tokens": tot("input_tokens"), "cached_input_tokens": tot("cached_input_tokens"),
             "output_tokens": tot("output_tokens"), "reasoning_tokens": tot("reasoning_tokens"),
             "latency_p50_s": statistics.median(lat), "latency_p90_s": lat[int(0.9 * (len(lat) - 1))], "latency_max_s": lat[-1],
             "cost_usd": round(tot("cost_usd"), 5), "cost_counted_usd": round(tot("cost_counted_usd"), 5)}
        s["cost_per_1000_examples_usd"] = round(1000 * s["cost_usd"] / n, 4) if n else None
        # Throughput of the run itself: a single trial request sent before the run is left out.
        timed = sorted(ok, key=lambda u: u["started"])
        if len(timed) > 2 and seconds_of(timed[1]["started"]) - seconds_of(timed[0]["finished"]) > 5:
            timed = timed[1:]
        wall = max(seconds_of(u["finished"]) for u in timed) - min(seconds_of(u["started"]) for u in timed)
        s["run_requests"], s["run_seconds"] = len(timed), wall
        s["examples_per_minute"] = round(60 * sum(u["examples"] for u in timed) / wall) if wall else None
        s["output_tokens_per_example"] = round(s["output_tokens"] / n, 1) if n else None
        s["reasoning_tokens_per_example"] = round(s["reasoning_tokens"] / n, 1) if n else None
        s["input_tokens_per_example"] = round(s["input_tokens"] / n, 1) if n else None
        use_rows.append(s)
    stats["usage"] = use_rows
    stats["cost_total_usd"] = round(sum(s["cost_usd"] for s in use_rows), 5)
    stats["cost_counted_total_usd"] = round(sum(s["cost_counted_usd"] for s in use_rows), 5)
    out += table(["Pass", "Model", "Effort", "Per request", "Requests", "Failed", "Examples", "Input tok.", "of which cached",
                  "Output tok.", "of which reasoning", "p50 s", "p90 s", "Examples a minute", "Cost $", "$ per 1,000"],
                 [[s["pass"], s["model"], s["effort"], s["examples_per_request"], s["requests"], s["failed_attempts"], s["examples"],
                   f"{s['input_tokens']:,}", f"{s['cached_input_tokens']:,}", f"{s['output_tokens']:,}", f"{s['reasoning_tokens']:,}",
                   f"{s['latency_p50_s']:.1f}", f"{s['latency_p90_s']:.1f}", s["examples_per_minute"], f"{s['cost_usd']:.4f}", s["cost_per_1000_examples_usd"]] for s in use_rows])
    out += [f"Total: ${stats['cost_total_usd']:.4f} by the usage the API reported (it reports cache writes, so this is "
            f"also the figure counted against the cap: ${stats['cost_counted_total_usd']:.4f}). Latency is per request. "
            "\"Examples a minute\" is measured over the wall-clock time of the run, with up to 8 requests in flight "
            "(timestamps are whole seconds, so short runs are rough). No request failed or was retried." if not any(
                s["failed_attempts"] for s in use_rows) else "Some requests failed; see the usage log.", ""]

    # 2. Against the first-pass judgments, weighted to the 1,080
    out += ["## 2. Against Fable's first-pass judgments (weighted to the 1,080 first-pass candidates)", ""]
    main = []
    stats["first_pass"] = {}
    fable_rate = sum(r["weight"] for r in fp if acc(first[r["id"]]["disposition"])) / sum(r["weight"] for r in fp)
    for name, arm in sorted(arms.items()):
        got = judged[name]
        have = [r for r in fp if r["id"] in got]
        if len(have) < 200:
            continue
        w = lambda cond: sum(r["weight"] for r in have if cond(r))  # noqa: E731
        f = lambda r: first[r["id"]]["disposition"]  # noqa: E731
        m = lambda r: got[r["id"]]["disposition"]  # noqa: E731
        total = w(lambda r: True)
        raw = Counter((f(r), m(r)) for r in have)
        s = {"examples": len(have), "weighted_total": round(total, 1),
             "accept_rate_model": w(lambda r: acc(m(r))) / total, "accept_rate_fable": w(lambda r: acc(f(r))) / total,
             "binary_agreement": w(lambda r: acc(m(r)) == acc(f(r))) / total,
             "three_way_agreement": w(lambda r: m(r) == f(r)) / total,
             "kappa_binary": kappa([(r["weight"], acc(f(r)), acc(m(r))) for r in have]),
             "model_accepts_given_fable_reject": ratio(w(lambda r: f(r) == "REJECT" and acc(m(r))), w(lambda r: f(r) == "REJECT")),
             "model_accepts_given_fable_questionable": ratio(w(lambda r: f(r) == "QUESTIONABLE" and acc(m(r))), w(lambda r: f(r) == "QUESTIONABLE")),
             "model_accepts_given_fable_not_accept": ratio(w(lambda r: not acc(f(r)) and acc(m(r))), w(lambda r: not acc(f(r)))),
             "model_not_accept_given_fable_accept": ratio(w(lambda r: acc(f(r)) and not acc(m(r))), w(lambda r: acc(f(r)))),
             "model_rejects_given_fable_accept": ratio(w(lambda r: acc(f(r)) and m(r) == "REJECT"), w(lambda r: acc(f(r)))),
             "of_model_accepted_share_fable_not_accept": ratio(w(lambda r: acc(m(r)) and not acc(f(r))), w(lambda r: acc(m(r)))),
             "of_model_accepted_share_fable_reject": ratio(w(lambda r: acc(m(r)) and f(r) == "REJECT"), w(lambda r: acc(m(r)))),
             "raw_confusion_fable_then_model": {f"{a}>{b}": raw[(a, b)] for a in D for b in D}}
        for label, key in (("by_source", lambda r: pool[r["id"]]["source"]), ("by_cell", lambda r: r["cell"]),
                           ("by_form", lambda r: r["form"]), ("by_task", lambda r: pool[r["id"]]["task"])):
            s[label] = {}
            for k in sorted({key(r) for r in have}):
                g = [r for r in have if key(r) == k]
                gw = lambda cond: sum(r["weight"] for r in g if cond(r))  # noqa: E731
                gt = gw(lambda r: True)
                s[label][k] = {"n": len(g), "accept_rate_fable": gw(lambda r: acc(f(r))) / gt, "accept_rate_model": gw(lambda r: acc(m(r))) / gt,
                               "binary_agreement": gw(lambda r: acc(m(r)) == acc(f(r))) / gt,
                               "model_not_accept_given_fable_accept": ratio(gw(lambda r: acc(f(r)) and not acc(m(r))), gw(lambda r: acc(f(r)))),
                               "model_accepts_given_fable_not_accept": ratio(gw(lambda r: not acc(f(r)) and acc(m(r))), gw(lambda r: not acc(f(r)))),
                               "n_fable_accept": sum(acc(f(r)) for r in g), "n_fable_not_accept": sum(not acc(f(r)) for r in g)}
        stats["first_pass"][name] = s
        main.append([name, len(have), pct(s["accept_rate_model"]), pct(s["binary_agreement"]), f"{s['kappa_binary']:.2f}", pct(s["three_way_agreement"]),
                     pct(s["model_accepts_given_fable_reject"]), pct(s["model_accepts_given_fable_questionable"]),
                     pct(s["model_not_accept_given_fable_accept"]), pct(s["model_rejects_given_fable_accept"]),
                     pct(s["of_model_accepted_share_fable_not_accept"])])
    out += [f"Fable accepts {pct(fable_rate)} of these candidates.", ""]
    out += table(["Pass", "Examples", "Model accepts", "Agrees on accept or not", "Kappa", "Same disposition of three",
                  "Accepts what Fable rejected", "Accepts what Fable found questionable", "Does not accept what Fable accepted",
                  "Rejects what Fable accepted", "Of what the model accepts, Fable did not"], main)
    out += ["Unweighted counts (Fable's disposition, then the model's):", ""]
    out += table(["Pass"] + [f"{a[0]}→{b[0]}" for a in D for b in D],
                 [[name] + [s["raw_confusion_fable_then_model"][f"{a}>{b}"] for a in D for b in D] for name, s in stats["first_pass"].items()])
    for label, title in (("by_cell", "By source and task"), ("by_form", "By analogy form")):
        out += [f"### {title}", "", "For each pass: share accepted by the model (Fable's share in the first column), agreement on "
                "accept or not, and the share of Fable-accepted examples the model does not accept. Weighted; n is the number of examples judged.", ""]
        keys = sorted({k for s in stats["first_pass"].values() for k in s[label]})
        head = ["Cell", "n", "Fable accepts"] + [f"{name.removeprefix('cal_')}: accepts / agrees / drops" for name in stats["first_pass"]]
        body = []
        for k in keys:
            any_s = next(iter(stats["first_pass"].values()))[label][k]
            body.append([k, any_s["n"], pct(any_s["accept_rate_fable"])] + [
                f"{pct(s[label][k]['accept_rate_model'])} / {pct(s[label][k]['binary_agreement'])} / {pct(s[label][k]['model_not_accept_given_fable_accept'])}"
                for s in stats["first_pass"].values()])
        out += table(head, body)

    # 3. The side-check sample: stable and unstable Fable judgments
    out += ["## 3. The side-check sample (90 examples, each judged twice by Fable)", "",
            "\"Stable\" means Fable's two checks gave the same disposition (76 of 90); on the other 14 they differed. "
            "The last columns set each judge beside Fable's two checks in the same way as the two checks stand to each other "
            f"(same disposition on {sum(check1[r['id']]['disposition'] == check2[r['id']]['disposition'] for r in side)} of 90; "
            f"same on accept or not on {sum(acc(check1[r['id']]['disposition']) == acc(check2[r['id']]['disposition']) for r in side)} of 90).", ""]
    stable = [r for r in side if check1[r["id"]]["disposition"] == check2[r["id"]]["disposition"]]
    unstable = [r for r in side if r not in stable]
    st_acc = [r for r in stable if acc(check1[r["id"]]["disposition"])]
    st_not = [r for r in stable if not acc(check1[r["id"]]["disposition"])]
    stats["side_check"] = {"stable": len(stable), "stable_accept": len(st_acc), "stable_not_accept": len(st_not), "unstable": len(unstable), "arms": {}}
    body = []
    for name in sorted(arms):
        got = judged[name]
        if sum(r["id"] in got for r in side) < 60:
            continue
        m = lambda r: got[r["id"]]["disposition"]  # noqa: E731
        s = {"stable_same_disposition": sum(m(r) == check1[r["id"]]["disposition"] for r in stable),
             "stable_accept_model_accepts": sum(acc(m(r)) for r in st_acc),
             "stable_not_accept_model_does_not": sum(not acc(m(r)) for r in st_not),
             "stable_reject_model_accepts": sum(acc(m(r)) for r in stable if check1[r["id"]]["disposition"] == "REJECT"),
             "stable_reject": sum(check1[r["id"]]["disposition"] == "REJECT" for r in stable),
             "unstable_model_accepts": sum(acc(m(r)) for r in unstable),
             "unstable_same_as_one_check": sum(m(r) in (check1[r["id"]]["disposition"], check2[r["id"]]["disposition"]) for r in unstable),
             "same_as_check1": sum(m(r) == check1[r["id"]]["disposition"] for r in side),
             "same_as_check2": sum(m(r) == check2[r["id"]]["disposition"] for r in side),
             "binary_same_as_check1": sum(acc(m(r)) == acc(check1[r["id"]]["disposition"]) for r in side),
             "binary_same_as_check2": sum(acc(m(r)) == acc(check2[r["id"]]["disposition"]) for r in side),
             "model_dispositions": dict(Counter(m(r) for r in side))}
        stats["side_check"]["arms"][name] = s
        body.append([name, f"{s['stable_same_disposition']}/{len(stable)}", f"{s['stable_accept_model_accepts']}/{len(st_acc)}",
                     f"{s['stable_not_accept_model_does_not']}/{len(st_not)}", f"{s['stable_reject_model_accepts']}/{s['stable_reject']}",
                     f"{s['unstable_model_accepts']}/{len(unstable)}", f"{s['unstable_same_as_one_check']}/{len(unstable)}",
                     f"{s['same_as_check1']} and {s['same_as_check2']}", f"{s['binary_same_as_check1']} and {s['binary_same_as_check2']}"])
    pilot = {p["id"]: p["pattern"] for p in read_jsonl(WORK.parent / "pilot_v1" / "judgments_merged.jsonl")}
    six_acc = [r for r in st_acc if pilot[r["id"]] == "all ACCEPT"]
    six_not = [r for r in st_not if pilot[r["id"]] == "none ACCEPT"]
    for name, s in stats["side_check"]["arms"].items():
        s["six_accept_model_accepts"] = sum(acc(judged[name][r["id"]]["disposition"]) for r in six_acc)
        s["six_not_accept_model_does_not"] = sum(not acc(judged[name][r["id"]]["disposition"]) for r in six_not)
    stats["side_check"].update({"six_accept": len(six_acc), "six_not_accept": len(six_not)})
    out += table(["Pass", "Stable: same disposition", "Stable accepted: model accepts", "Stable not accepted: model does not",
                  "Stable rejected: model accepts", "Unstable: model accepts", "Unstable: same as one of the two checks",
                  "Same disposition as check 1 and as check 2 (of 90)", "Same on accept or not (of 90)"], body)
    out += ["The most stable Fable judgments are those that never varied over six judgments: the four passes of the pilot "
            f"(judge prompt 1) and the two checks (judge prompt 2). {len(six_acc)} examples were accepted all six times and "
            f"{len(six_not)} were not accepted any of the six times.", ""]
    out += table(["Pass", f"Accepted six times of six ({len(six_acc)}): model accepts", f"Never accepted in six ({len(six_not)}): model does not accept"],
                 [[name, s["six_accept_model_accepts"], s["six_not_accept_model_does_not"]] for name, s in stats["side_check"]["arms"].items()])
    out += ["The side-check sample is not a cross-section: it was drawn evenly over sources, forms and tasks, and 66 of its "
            "90 examples are the ones the pilot's four passes did not all accept. Section 2 is the cross-section.", ""]

    # 4. Batching: the 100 judged ten to a request, again ten to a request, and one to a request
    out += ["## 4. One example to a request against ten (the 100 examples judged both ways)", "",
            "For each model: ten to a request against a second run of ten to a request with other batch companions "
            "(what repeating the same procedure changes), and ten against one to a request.", ""]
    ind = [r for r in rows if r["individual"]]
    stats["batching"] = {}
    body = []
    passes = sorted(arms)
    for a in passes:
        for b in passes:
            if a >= b or arms[a]["model"] != arms[b]["model"] or arms[a]["reasoning_effort"] != arms[b]["reasoning_effort"]:
                continue
            both = [r for r in ind if r["id"] in judged[a] and r["id"] in judged[b]]
            if len(both) < 50:
                continue
            da = lambda r: judged[a][r["id"]]["disposition"]  # noqa: E731
            db = lambda r: judged[b][r["id"]]["disposition"]  # noqa: E731
            ref = lambda r: first[r["id"]]["disposition"] if r["stratum"] == "first_pass" else check1[r["id"]]["disposition"]  # noqa: E731
            s = {"n": len(both), "same_disposition": sum(da(r) == db(r) for r in both), "same_binary": sum(acc(da(r)) == acc(db(r)) for r in both),
                 "accepts_a": sum(acc(da(r)) for r in both), "accepts_b": sum(acc(db(r)) for r in both),
                 "a_binary_agreement_with_fable": sum(acc(da(r)) == acc(ref(r)) for r in both),
                 "b_binary_agreement_with_fable": sum(acc(db(r)) == acc(ref(r)) for r in both)}
            stats["batching"][f"{a} vs {b}"] = s
            body.append([a, b, s["n"], s["same_disposition"], s["same_binary"], s["accepts_a"], s["accepts_b"],
                         s["a_binary_agreement_with_fable"], s["b_binary_agreement_with_fable"]])
    out += table(["Pass A", "Pass B", "Examples", "Same disposition", "Same on accept or not", "A accepts", "B accepts",
                  "A agrees with Fable (accept or not)", "B agrees with Fable"], body)
    out += ["The Fable judgment used in the last two columns is the first-pass one, or check 1 for side-check examples.", ""]

    # 5. Defects named by each judge, weighted, first-pass sample
    out += ["## 5. Defects named (share of first-pass candidates given each defect, weighted)", ""]
    names = ["Fable"] + list(stats["first_pass"])
    counts = {}
    for name in names:
        got = first if name == "Fable" else judged[name]
        c = Counter()
        for r in fp:
            if r["id"] in got:
                for d in got[r["id"]]["defects"]:
                    c[d] += r["weight"]
        counts[name] = c
    total = sum(r["weight"] for r in fp)
    defects = sorted({d for c in counts.values() for d in c}, key=lambda d: -counts["Fable"][d])
    stats["defects"] = {name: {d: round(c[d] / total, 4) for d in defects} for name, c in counts.items()}
    out += table(["Defect"] + [n.removeprefix("cal_") for n in names], [[d] + [pct(counts[n][d] / total) for n in names] for d in defects])

    # 6. The judges against one another
    full = ["first"] + list(stats["first_pass"])
    out += ["## 6. The judges against one another (first-pass candidates, weighted)", "",
            "Agreement on accept or not, and kappa. The first row and column are Fable's first pass.", ""]
    matrix = {}
    for a in full:
        matrix[a] = {}
        for b in full:
            pairs = [(r["weight"], acc(judged[a][r["id"]]["disposition"]), acc(judged[b][r["id"]]["disposition"])) for r in fp]
            matrix[a][b] = (sum(w for w, x, y in pairs if x == y) / total, kappa(pairs))
    stats["between_judges"] = {a: {b: {"binary_agreement": round(v[0], 4), "kappa": round(v[1], 3)} for b, v in row.items()} for a, row in matrix.items()}
    label = lambda n: "Fable" if n == "first" else n.removeprefix("cal_")  # noqa: E731
    out += table([""] + [label(b) for b in full], [[label(a)] + ["" if a == b else f"{pct(matrix[a][b][0])} / {matrix[a][b][1]:.2f}" for b in full] for a in full])

    # 7. Where the stronger API judges are of one mind against Fable
    trio = [n for n in ("cal_terra_low_b10", "cal_terra_medium_b10", "cal_sol_low_b10") if n in stats["first_pass"]]
    if len(trio) == 3:
        fd = lambda r: first[r["id"]]["disposition"]  # noqa: E731
        md = lambda n, r: judged[n][r["id"]]["disposition"]  # noqa: E731
        wsum = lambda g: sum(r["weight"] for r in g)  # noqa: E731
        fa, fn = [r for r in fp if acc(fd(r))], [r for r in fp if not acc(fd(r))]
        a_none = [r for r in fa if not any(acc(md(n, r)) for n in trio)]
        a_all = [r for r in fa if all(acc(md(n, r)) for n in trio)]
        n_all = [r for r in fn if all(acc(md(n, r)) for n in trio)]
        n_none = [r for r in fn if not any(acc(md(n, r)) for n in trio)]
        stats["consensus"] = {"judges": trio, "fable_accept_none_accepts": {"n": len(a_none), "share": wsum(a_none) / wsum(fa)},
                              "fable_accept_all_accept": {"n": len(a_all), "share": wsum(a_all) / wsum(fa)},
                              "fable_not_accept_all_accept": {"n": len(n_all), "share": wsum(n_all) / wsum(fn)},
                              "fable_not_accept_none_accepts": {"n": len(n_none), "share": wsum(n_none) / wsum(fn)},
                              "defects_of_fable_accept_none_accepts": {n: dict(Counter(d for r in a_none for d in judged[n][r["id"]]["defects"])) for n in trio},
                              "cells_of_fable_accept_none_accepts": dict(Counter(r["cell"] for r in a_none))}
        out += ["## 7. Terra (low), Terra (medium) and Sol (low) taken together against Fable", "",
                f"Of the candidates Fable accepted, all three accept {pct(wsum(a_all) / wsum(fa))} and none of the three accepts "
                f"{pct(wsum(a_none) / wsum(fa))} ({len(a_none)} examples of the sample). Of the candidates Fable did not accept, "
                f"none of the three accepts {pct(wsum(n_none) / wsum(fn))} and all three accept {pct(wsum(n_all) / wsum(fn))} "
                f"({len(n_all)} examples). Weighted shares.", ""]

    # 8. Why each judge does not accept what Fable accepted, by analogy form
    out += ["## 8. Defects named where a judge does not accept what Fable accepted (examples of the sample, unweighted)", ""]
    forms = sorted({r["form"] for r in fp})
    body = []
    stats["defects_on_fable_accepted"] = {}
    for name in stats["first_pass"]:
        stats["defects_on_fable_accepted"][name] = {}
        for form in forms:
            g = [r for r in fp if r["form"] == form and acc(first[r["id"]]["disposition"]) and not acc(judged[name][r["id"]]["disposition"])]
            c = Counter(d for r in g for d in judged[name][r["id"]]["defects"])
            stats["defects_on_fable_accepted"][name][form] = {"examples": len(g), "defects": dict(c)}
            body.append([name.removeprefix("cal_"), form, len(g), ", ".join(f"{d} {n}" for d, n in c.most_common(4))])
    out += table(["Pass", "Form", "Examples", "Defects named most often"], body)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (OUT / "statistics.json").write_text(json.dumps(stats, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    keep = ("budget", "pass", "job", "batch", "examples", "model_requested", "model_returned", "reasoning_effort", "max_output_tokens",
            "attempt", "status", "error", "http_status", "started", "finished", "latency_s", "input_tokens", "cached_input_tokens",
            "cache_write_tokens", "output_tokens", "reasoning_tokens", "cost_usd", "cost_counted_usd", "cost_assumed",
            "prompt_sha256", "request_format_sha256")
    write_jsonl(OUT / "api_usage.jsonl", [{k: u[k] for k in keep if k in u} for u in usage])
    # The calibration judgments without their reasons (a reason may quote the example).
    cal = [j for name in sorted(arms) for j in sorted(judged[name].values(), key=lambda j: j["id"])]
    write_jsonl(OUT / "judgments.jsonl", [{k: v for k, v in j.items() if k not in ("reason", "judge")} for j in cal])
    print("\n".join(out))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("sample", "report"))
    args = parser.parse_args()
    sample() if args.command == "sample" else report()


if __name__ == "__main__":
    main()
