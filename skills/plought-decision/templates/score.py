#!/usr/bin/env python3
"""Score a Plought-style decision.md: weighted sum + TOPSIS.

Stdlib only. Parses the template frontmatter (criteria/alternatives
flow mappings). Scores are 0-10 raw values; direction lower|higher.
Usage: score.py decision.md
"""
import math, re, sys

def parse(text):
    fm = text.split("---", 2)[1]
    criteria = [{"name": n, "weight": float(w), "direction": d}
                for n, w, d in re.findall(
                    r"\{name:\s*([\w-]+),\s*weight:\s*([\d.]+),\s*direction:\s*(lower|higher)\}", fm)]
    alternatives = []
    for name, scores in re.findall(r'\{name:\s*"([^"]+)",\s*scores:\s*\{([^}]+)\}\}', fm):
        alternatives.append({"name": name, "scores": {
            k: float(v) for k, v in re.findall(r"([\w-]+):\s*([\d.]+)", scores)}})
    return criteria, alternatives

def main(path):
    criteria, alts = parse(open(path).read())
    if not criteria or not alts:
        sys.exit("error: no criteria/alternatives parsed — check frontmatter")
    total_w = sum(c["weight"] for c in criteria)
    if abs(total_w - 1.0) > 1e-6:
        sys.exit(f"error: weights sum to {total_w}, must sum to 1")
    for a in alts:
        missing = [c["name"] for c in criteria if c["name"] not in a["scores"]]
        if missing:
            sys.exit(f"error: {a['name']} missing scores {missing}")
        bad = {k: v for k, v in a["scores"].items() if not 0 <= v <= 10}
        if bad:
            sys.exit(f"error: {a['name']} scores out of 0-10: {bad}")
    # Weighted sum: normalise direction so higher is always better.
    ws = {a["name"]: sum(c["weight"] * (a["scores"][c["name"]] if c["direction"] == "higher"
                                         else 10 - a["scores"][c["name"]])
                         for c in criteria) for a in alts}
    # TOPSIS on raw values with direction-aware ideal points.
    norm = {c["name"]: math.sqrt(sum(a["scores"][c["name"]] ** 2 for a in alts)) or 1
            for c in criteria}
    weighted = {a["name"]: {c["name"]: c["weight"] * a["scores"][c["name"]] / norm[c["name"]]
                            for c in criteria} for a in alts}
    ideal, anti = {}, {}
    for c in criteria:
        vals = [weighted[a["name"]][c["name"]] for a in alts]
        ideal[c["name"]] = max(vals) if c["direction"] == "higher" else min(vals)
        anti[c["name"]] = min(vals) if c["direction"] == "higher" else max(vals)
    topsis = {}
    for a in alts:
        d_pos = math.sqrt(sum((weighted[a["name"]][c["name"]] - ideal[c["name"]]) ** 2
                              for c in criteria))
        d_neg = math.sqrt(sum((weighted[a["name"]][c["name"]] - anti[c["name"]]) ** 2
                              for c in criteria))
        topsis[a["name"]] = d_neg / (d_pos + d_neg) if d_pos + d_neg else 0.5
    for label, scores in (("Weighted sum", ws), ("TOPSIS", topsis)):
        print(f"{label}:")
        for name, s in sorted(scores.items(), key=lambda kv: -kv[1]):
            print(f"  {s:.3f}  {name}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "decision.md")
