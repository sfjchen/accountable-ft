"""Per pair (same facts, moved rule vs original rule): did the answer follow the rule change?
  both_right   right on both records: read the moved threshold
  same_prior   same answer on both, equal to the original-rule decision: ignored the move, kept the real threshold
  same_moved   same answer on both, equal to the moved-rule decision: wrong on the control
  other        anything else (a cannot determine, or both wrong the other way)
Run from the repo root: python analysis/e1_pairs.py"""
import json, sys, random
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, ".")
import evaluate as ev
FILES = ["mortgage-split-pc", "snap-pc", "dependent-pc"]
recs = {r["id"]: r for f in FILES for r in map(json.loads, open(f"data/{f}.jsonl"))}
def boot(g, B=2000):
    keys, rng = sorted(g), random.Random(0)
    tot = [x for k in keys for x in g[k]]; mu = sum(tot) / len(tot); bs = []
    for _ in range(B):
        s = [g[keys[rng.randrange(len(keys))]] for _ in keys]; bs.append(sum(map(sum, s)) / sum(map(len, s)))
    bs.sort(); return mu, bs[50], bs[1949]
P = {}
for c in ("account", "decision"):
    for m in ("inv", "real", "mix", "gm", "ts"):
        pairs = defaultdict(dict)
        for f in FILES:
            for s in range(3):
                p = Path(f"runs/{f}-rm-{m}-{c}-e2-s{s}.jsonl")
                if not p.exists(): continue
                _, maj = ev.votes([json.loads(l) for l in open(p)])
                for rid, d in maj.items():
                    r = recs.get(rid)
                    if r and r.get("variant") == "base" and r.get("pc_role"):
                        pairs[(f, r["pc_source"], s)][r["pc_role"]] = (d, r)
        if not pairs: continue
        P[(c, m)] = pairs
        for split in ("all", *FILES):
            G = defaultdict(lambda: defaultdict(list)); n = 0
            for (f, src, s), v in pairs.items():
                if len(v) < 2 or (split != "all" and f != split): continue
                (dc, rc), (dk, rk) = v["conflict"], v["control"]
                gc, gk = rc["gold"]["decision"], rk["gold"]["decision"]
                cls = ("both_right" if dc == gc and dk == gk else "same_prior" if dc == dk == gk else
                       "same_moved" if dc == dk == gc else "other")
                for k in ("both_right", "same_prior", "same_moved", "other"):
                    G[k][f + rc["policy_id"]].append(cls == k)
                n += 1
            print(f"{c:8s} {m:4s} {split:18s} n={n:4d} " + "  ".join(
                f"{k}={boot(G[k])[0]:.3f} [{boot(G[k])[1]:.3f}, {boot(G[k])[2]:.3f}]" for k in ("both_right", "same_prior", "same_moved")))
        print()
