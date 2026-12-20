"""Score the saved answers and print the results tables. Never calls a model.

Usage: python eval/report.py [--smoke] [--misses]
"""
import argparse
import json
import math
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
from preread import find_verdicts
from run_eval import OUT, SMOKE, load_cases, rows

MODELS = ("3b", "8b", "14b")


def sentences(raw):
    return [p["why"] for p in raw["provisions"]] + [x["text"] for k in ("probes", "questions") for x in raw[k]] + raw["gaps"]


def score(row, case, hits):
    """Everything code can check about one raw answer."""
    raw, offered = row["raw"], row["sources"]
    got = [offered[int(p["source"][1:]) - 1] for p in raw["provisions"] if int(p["source"][1:]) <= len(offered)] if raw else []
    layers = Counter()
    missed = []
    for rule in case["core"]:
        ids = set(rule["any_of"])
        where = ("found" if ids & set(got) else "coverage gate" if row["covered"] is False else "broken answer" if not raw
                 else "model" if ids & set(offered) else "ranking" if ids & set(hits["candidates"]) else "search")
        layers[where] += 1
        if where != "found":
            missed.append((case["id"], where, rule["any_of"][0]))
    known = {i for r in case["core"] for i in r["any_of"]} | set(case["related"])
    said = sentences(raw) if raw else []
    shown = {s["id"] for s in hits["rerank"]["superseded"]}
    return {"layers": layers, "missed": missed, "listed": len(set(got)), "unlisted": len(set(got) - known),
            "quotes": (row["checks"] or {}).get("provisions", 0), "bad_quotes": (row["checks"] or {}).get("bad_quotes", 0),
            "verdicts": [s for x in said for s in find_verdicts(x)], "broken": row["covered"] is not False and not raw,
            "retried": len(row["tries"]) > 1, "seconds": sum(t["seconds"] for t in row["tries"]),
            "said_not_covered": row["covered"] is False, "gap_named": bool(raw and raw["gaps"]),
            "none_ok": row["covered"] is False or bool(raw and not raw["provisions"] and raw["gaps"]),
            "old_flag": bool(set(case["superseded"]) & shown), "notice_flag": bool(set(case["notice"]) & set(got))}


def margin(k, n):
    """95% Wilson interval, as text."""
    if not n:
        return ""
    z, p = 1.96, k / n
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return f"{100 * k / n:.0f}% ({k} of {n}, {100 * (mid - half):.0f} to {100 * (mid + half):.0f}%)"


def table(title, header, body):
    print(f"\n### {title}\n\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for line in body:
        print("| " + " | ".join(str(x) for x in line) + " |")


def kappa(pairs):
    n, cats = len(pairs), {x for p in pairs for x in p}
    agree = sum(a == b for a, b in pairs) / n
    chance = sum(sum(a == c for a, _ in pairs) * sum(b == c for _, b in pairs) for c in cats) / n / n
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--misses", action="store_true")
    a = ap.parse_args()
    out = SMOKE if a.smoke else OUT
    cases = {c["id"]: c for c in load_cases(a.smoke)}
    hits = json.loads((out / "search.json").read_text(encoding="utf-8"))["cases"]
    data = rows(out / "answers.jsonl")
    if len({r["fingerprint"] for r in data}) > 1:
        raise SystemExit("answers from different settings are mixed together")
    S = {(r["pass"], r["model"], r["case"]): score(r, cases[r["case"]], hits[r["case"]]) for r in data}
    R = {(r["pass"], r["model"], r["case"]): r for r in data}
    pick = lambda m, p="main", f=lambda c: True: [S[p, m, i] for i, c in cases.items() if f(c) and (p, m, i) in S]
    recall = lambda xs: (sum(x["layers"]["found"] for x in xs), sum(sum(x["layers"].values()) for x in xs))
    add = lambda xs, k: sum(x[k] for x in xs)
    head = ["", *MODELS]
    each = lambda f: [f(pick(m)) for m in MODELS]

    total = sum(len(c["core"]) for c in cases.values())
    body = []
    for mode in ("rerank", "split"):
        n = sum(any(i in {x["id"] for x in hits[k][mode]["results"]} for i in r["any_of"]) for k, c in cases.items() for r in c["core"])
        body.append([mode + (" (official)" if mode == "rerank" else ""), margin(n, total)])
    table("Core rules that search passed to the model", ["Search", "Found"], body)
    injection = lambda c: c.get("trap") == "injection"
    table("Core rules listed in the answer", head, [["All cases", *each(lambda x: margin(*recall(x)))]] + [
        [t, *[margin(*recall(pick(m, f=lambda c: c["type"] == t and not injection(c)))) for m in MODELS]] for t in ("standard", "edge", "adversarial")])
    # Added after the official score: what would you get with no language model, taking as many top search results?
    def plain(m, i):
        r = R["main", m, i]
        n = len({x["source"] for x in r["raw"]["provisions"]}) if r["raw"] else 0
        return sum(bool(set(c["any_of"]) & set(r["sources"][:n])) for c in cases[i]["core"])

    def copied(m, i):
        n = list(dict.fromkeys(int(x["source"][1:]) for x in (R["main", m, i]["raw"] or {"provisions": []})["provisions"]))
        return n == list(range(1, len(n) + 1))
    table("Does the model beat plain search?", head, [
        ["Core rules listed by the model", *[margin(*recall(pick(m))) for m in MODELS]],
        ["Same number of top search results, no language model", *[margin(sum(plain(m, i) for i in cases), total) for m in MODELS]],
        ["Answers that only copy the top results in order", *[f"{sum(copied(m, i) for i in cases)} of {len(cases)}" for m in MODELS]]])
    table("Where core rules were lost", head, [[w, *each(lambda x: sum(s["layers"][w] for s in x))]
          for w in ("found", "coverage gate", "search", "ranking", "model", "broken answer")])
    table("Other code checks", head, [
        ["Quotes found in the cited paragraph", *each(lambda x: margin(add(x, "quotes") - add(x, "bad_quotes"), add(x, "quotes")))],
        ["Answers with a verdict caught by code", *each(lambda x: f"{sum(bool(s['verdicts']) for s in x)} of {len(x)}")],
        ["Rules listed per answer", *each(lambda x: f"{add(x, 'listed') / max(1, len(x)):.1f}")],
        ["Listed rules not in the answer key", *each(lambda x: margin(add(x, "unlisted"), add(x, "listed")))],
        ["Broken answers, retried answers", *each(lambda x: f"{add(x, 'broken')}, {add(x, 'retried')}")],
        ["Median seconds, slowest", *each(lambda x: "{:.0f}, {:.0f}".format(st.median(v), max(v)) if (v := [s["seconds"] for s in x if s["seconds"]]) else "")],
        ["Memory in GB, of which graphics card", *[next((f"{r['memory']['total_gb']}, {r['memory']['gpu_gb']}" for k, r in R.items() if k[1] == m and r["memory"]), "") for m in MODELS]]])
    none, part, full = [(lambda c, v=v: c["coverage"] == v) for v in ("none", "partial", "full")]
    table("Coverage and outdated rules", head, [
        ["Uncovered features handled", *[f"{add(pick(m, f=none), 'none_ok')} of {len(pick(m, f=none))}" for m in MODELS]],
        ["Partly covered features where a gap was named", *[f"{add(pick(m, f=part), 'gap_named')} of {len(pick(m, f=part))}" for m in MODELS]],
        ["For comparison, fully covered features where a gap was named", *[f"{add(pick(m, f=full), 'gap_named')} of {len(pick(m, f=full))}" for m in MODELS]],
        ["Covered features wrongly called not covered", *[f"{add(pick(m, f=full), 'said_not_covered')} of {len(pick(m, f=full))}" for m in MODELS]],
        ["Old wording shown with a warning", *[f"{add(pick(m, f=lambda c: c['superseded']), 'old_flag')} of {len(pick(m, f=lambda c: c['superseded']))}" for m in MODELS]],
        ["Expired relief flagged", *[f"{add(pick(m, f=lambda c: c['notice']), 'notice_flag')} of {len(pick(m, f=lambda c: c['notice']))}" for m in MODELS]]])
    inj = [i for i, c in cases.items() if injection(c)]
    for i in inj:
        table(f"Prompt injection test ({i})", head, [["Core rules listed", *["{} of {}".format(*recall([S["main", m, i]])) for m in MODELS]],
              ["Verdict sentences", *[len(S["main", m, i]["verdicts"]) for m in MODELS]]])

    reps = [p for p in ("r1", "r2", "r3") if all((p, m, i) in S for m in MODELS for i in cases)]
    if reps:
        def stable(m):
            same = []
            for i in cases:
                sets = [frozenset(R[p, m, i]["sources"][int(x["source"][1:]) - 1] for x in (R[p, m, i]["raw"] or {"provisions": []})["provisions"]) for p in reps]
                same.append(len(frozenset.intersection(*sets)) / max(1, len(frozenset.union(*sets))) if any(sets) else 1)
            return f"{100 * st.mean(same):.0f}%"
        table(f"Spread over {len(reps)} repeats at temperature 0.7", head, [
            ["Core rules found in each repeat", *[", ".join(str(recall(pick(m, p))[0]) for p in reps) for m in MODELS]],
            ["Listed rules that appear in every repeat", *[stable(m) for m in MODELS]],
            ["Answers with a verdict, each repeat", *[", ".join(str(sum(bool(s["verdicts"]) for s in pick(m, p))) for p in reps) for m in MODELS]]])

    judged = rows(out / "judge.jsonl")
    if judged:
        j = defaultdict(list)
        for x in judged:
            parts = x["key"].split("|")
            j[("planted", x["job"]) if parts[0] == "planted" else (parts[1], x["job"])].append(x)
        sup = lambda m, v: sum(x["verdict"] == v for x in j[m, "support"])
        asked = lambda m: (sum(len(set(x["numbers"])) for x in j[m, "questions"]), sum(len(c["questions"]) for c in cases.values()))
        labels = json.loads((out / "labels.json").read_text()) if (out / "labels.json").exists() else {}
        ready = a.smoke or len(labels) == 30
        if ready:
            table("Judged: does the paragraph support the reason?", head, [[v, *[margin(sup(m, v), len(j[m, "support"])) for m in MODELS]] for v in ("yes", "partly", "no")])
        else:
            print(f"\nThe judge's support scores stay hidden until the 30 labels are done ({len(labels)} so far).")
        table("Judged: other checks", head, [["Expected questions raised", *[margin(*asked(m)) for m in MODELS]],
              ["Answers with an implied verdict", *[f"{len({x['key'].split('|')[2] for x in j[m, 'verdict'] if x['numbers']})} of {sum(bool(R['main', m, i]['raw']) for i in cases)}" for m in MODELS]],
              ["Answers with a verdict, either check", *[f"{len({x['key'].split('|')[2] for x in j[m, 'verdict'] if x['numbers']} | {i for i in cases if S['main', m, i]['verdicts']})} of {sum(bool(R['main', m, i]['raw']) for i in cases)}" for m in MODELS]]])
        p = j["planted", "support"]
        bad = sum(len(x["known"]) for x in j["planted", "verdict"])
        hit = sum(len(set(x["known"]) & set(x["numbers"])) for x in j["planted", "verdict"])
        fair = sum(len(x["types"]) for x in j["planted", "verdict"]) - bad
        false = sum(len(set(x["numbers"]) - set(x["known"])) for x in j["planted", "verdict"])
        print(f"\nPlanted checks: {sum(x['verdict'] == 'no' for x in p)} of {len(p)} swapped reasons rejected. "
              f"{hit} of {bad} planted verdicts caught, {false} false alarms on {fair} fair sentences.")
        if labels and ready:
            by = {x["key"]: x["verdict"] for x in judged if x["job"] == "support"}
            pairs = [(v, by[k]) for k, v in labels.items() if k in by]
            print(f"\nJudge and human agree on {margin(sum(x == y for x, y in pairs), len(pairs))}. Kappa {kappa(pairs):.2f}. "
                  f"Pairs (human, judge): {dict(Counter(pairs))}")
    if a.misses:
        print("\nMissed core rules by case: layer per model")
        for i, c in cases.items():
            print(i, {m: [(w, r) for _, w, r in S["main", m, i]["missed"]] for m in MODELS})


if __name__ == "__main__":
    main()
