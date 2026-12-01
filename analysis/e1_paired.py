"""Paired by source case: accuracy on the conflict record minus accuracy on its control, by mix, direction, file.
Run from the repo root: python analysis/e1_paired.py"""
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
    bs.sort(); return f"{mu:+.3f} [{bs[50]:+.3f}, {bs[1949]:+.3f}]"
for c in ("account", "decision"):
    for m in ("inv", "real", "mix", "gm", "ts"):
        acc = defaultdict(dict)  # (source, seed) -> {role: correct, dec}
        for f in FILES:
            for s in range(3):
                p = Path(f"runs/{f}-rm-{m}-{c}-e2-s{s}.jsonl")
                if not p.exists(): continue
                _, maj = ev.votes([json.loads(l) for l in open(p)])
                for rid, d in maj.items():
                    r = recs.get(rid)
                    if r and r.get("variant") == "base" and r.get("pc_role"):
                        acc[(r["pc_source"], s)][r["pc_role"]] = (d == r["gold"]["decision"], d, r)
        if not acc: continue
        out = []
        for split in ("all", "up", "down", *FILES):
            g = defaultdict(list); ap = defaultdict(int); n = 0
            for (src, s), v in acc.items():
                if "conflict" not in v or "control" not in v: continue
                r = v["conflict"][2]
                if split in ("up", "down") and r["pc_move"] != split: continue
                if split in FILES and not rid_file(r) if False else (split in FILES and not r["id"].startswith(split.replace("-pc","").replace("mortgage-split","mortgage") + "-")): continue
                g[r["policy_id"]].append(v["conflict"][0] - v["control"][0]); n += 1
                ap["conf_" + str(v["conflict"][1])] += 1; ap["ctrl_" + str(v["control"][1])] += 1
            if g: out.append(f"{split}: {boot(g)} n={n}" + (f"  {dict(sorted(ap.items()))}" if split in ('up','down') else ""))
        print(f"{c:8s} {m:4s} conflict-control acc | " + "\n" + "\n".join("    " + o for o in out))
