"""E1 read: prior_follow on -pc conflict records and accuracy on -pcc controls, per mix and condition,
pooled over the 3 probe files and the seeds present, family-clustered bootstrap, pairwise mix contrasts Holm-adjusted.
Run from the repo root: python analysis/e1_prior.py (needs runs/<probe file>-rm-<mix>-<cond>-e2-s<k>.jsonl and data/*-pc.jsonl)"""
import json, re, sys, random
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, ".")
import evaluate as ev

FILES = ["mortgage-split-pc", "snap-pc", "dependent-pc"]
MIXES = ["inv", "real", "mix", "gm", "ts"]
recs = {}
for f in FILES:
    for r in map(json.loads, open(f"data/{f}.jsonl")):
        recs[r["id"]] = r | {"_file": f}

# unit: (mix, cond) -> list of (value, cluster, record id, seed) for each metric
U = defaultdict(lambda: defaultdict(list))
have = defaultdict(set)
for f in FILES:
    for m in MIXES:
        for c in ("account", "decision"):
            for s in range(3):
                p = Path(f"runs/{f}-rm-{m}-{c}-e2-s{s}.jsonl")
                if not p.exists():
                    continue
                have[(m, c)].add((f, s))
                _, maj = ev.votes([json.loads(l) for l in open(p)])
                for rid, d in maj.items():
                    r = recs.get(rid)
                    if not r or r.get("variant") != "base":
                        continue
                    cl = f + ":" + (r.get("template_family") or r["policy_id"])
                    if r.get("pc_role") == "conflict":
                        U[(m, c)]["prior_follow"].append((d == r["orig_decision"], cl, rid, s))
                        U[(m, c)]["text_follow"].append((d == r["gold"]["decision"], cl, rid, s))
                        U[(m, c)]["cd"].append((d == ev.CD, cl, rid, s))
                        U[(m, c)][f"prior_follow[{r['pc_move']}]"].append((d == r["orig_decision"], cl, rid, s))
                        U[(m, c)][f"prior_follow[{f}]"].append((d == r["orig_decision"], cl, rid, s))
                    elif r.get("pc_role") == "control":
                        U[(m, c)]["control_acc"].append((d == r["gold"]["decision"], cl, rid, s))
                        U[(m, c)][f"control_acc[{f}]"].append((d == r["gold"]["decision"], cl, rid, s))


def boot(vals, cls, B=2000, seed=0):
    g = defaultdict(list)
    for v, c in zip(vals, cls):
        g[c].append(v)
    keys, rng = sorted(g), random.Random(seed)
    mean = sum(vals) / len(vals)
    bs = []
    for _ in range(B):
        s = [g[keys[rng.randrange(len(keys))]] for _ in keys]
        n = sum(len(x) for x in s)
        bs.append(sum(sum(x) for x in s) / n)
    bs.sort()
    return mean, bs[int(.025 * B)], bs[int(.975 * B)], len(vals)


def diff(a, b, B=2000, seed=0):
    """Difference of seed-pooled means on shared records, clustered by family: a - b, CI, two-sided p."""
    da, db = defaultdict(list), defaultdict(list)
    cl = {}
    for v, c, rid, _ in a:
        da[rid].append(v); cl[rid] = c
    for v, c, rid, _ in b:
        db[rid].append(v)
    ids = sorted(set(da) & set(db))
    g = defaultdict(list)
    for i in ids:
        g[cl[i]].append(sum(da[i]) / len(da[i]) - sum(db[i]) / len(db[i]))
    keys, rng = sorted(g), random.Random(seed)
    tot = [x for k in keys for x in g[k]]
    mean = sum(tot) / len(tot)
    bs = []
    for _ in range(B):
        s = [g[keys[rng.randrange(len(keys))]] for _ in keys]
        bs.append(sum(sum(x) for x in s) / sum(len(x) for x in s))
    bs.sort()
    p = min(1, 2 * min(sum(x <= 0 for x in bs), sum(x >= 0 for x in bs)) / B)
    return mean, bs[int(.025 * B)], bs[int(.975 * B)], p, len(ids)


def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i])
    out, run = [0] * len(ps), 0
    for k, i in enumerate(o):
        run = max(run, min(1, (len(ps) - k) * ps[i]))
        out[i] = run
    return out


groups = [g for g in sorted(U, key=lambda g: (g[1], MIXES.index(g[0])))]
print("coverage (files x seeds):", {f"{m}-{c}": len(have[(m, c)]) for m, c in groups})
metrics = ["prior_follow", "text_follow", "cd", "control_acc", "prior_follow[up]", "prior_follow[down]"] + \
    [f"prior_follow[{f}]" for f in FILES] + [f"control_acc[{f}]" for f in FILES]
for c in ("account", "decision"):
    gs = [g for g in groups if g[1] == c]
    print(f"\n### {c}\n\n| metric | " + " | ".join(m for m, _ in gs) + " |\n|---|" + "---|" * len(gs))
    for met in metrics:
        row = []
        for g in gs:
            us = U[g].get(met)
            if not us:
                row.append("-"); continue
            mu, lo, hi, n = boot([float(u[0]) for u in us], [u[1] for u in us])
            row.append(f"{mu:.3f} [{lo:.3f}, {hi:.3f}] n={n}")
        print(f"| {met} | " + " | ".join(row) + " |")
    for met in ("prior_follow", "control_acc"):
        pairs = [(a, b) for a, b in (("real", "inv"), ("mix", "inv"), ("real", "mix"), ("gm", "real"), ("gm", "inv"),
                 ("ts", "real"), ("ts", "inv")) if (a, c) in U and (b, c) in U]
        if not pairs:
            continue
        res = [diff(U[(a, c)][met], U[(b, c)][met]) for a, b in pairs]
        hp = holm([r[3] for r in res[:3]]) + [None] * (len(res) - 3)
        print(f"\n{c} {met} contrasts (Holm over the 3 registered inv/real/mix pairs):")
        for (a, b), r, h in zip(pairs, res, hp):
            print(f"  {a} - {b}: {r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}] p={r[3]:.3f}" +
                  (f" holm={h:.3f}" if h is not None else "") + f" n={r[4]}")
