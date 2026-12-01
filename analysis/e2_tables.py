"""E2 tables: explanation correctness, accuracy and fact consistency per test and mix (inv, real, mix, gm, ts), seed mean
[min-max], from evaluate.py JSON files named e2-<file>.json (v1, mortgage-split, snap, dependent) in DIR.
Usage: python analysis/e2_tables.py DIR"""
import json, sys
from pathlib import Path
S = Path(sys.argv[1])
PRIMARY = "slice=unseen_family_train_vocab view=prose"
TESTS = {"grant": ("v1", "grant"), "trial": ("v1", "trial"), "mortgage": ("mortgage-split", None), "snap": ("snap", None),
         "review": ("v1", "review"), "dependent": ("dependent", None)}
MIX = ["inv", "real", "mix", "gm", "ts"]
J = {f: json.load(open(S / f"e2-{f}.json")) for f in {v[0] for v in TESTS.values()} if (S / f"e2-{f}.json").exists()}
def get(f, dom, g, met):
    sg = J[f]["seed_groups"].get(g)
    if not sg: return None
    m = sg["metrics"].get(PRIMARY + (f" domain={dom}" if dom else ""), {}).get(met)
    return m
for met, cond in (("expl_valid", "account"), ("acc_maj", "account"), ("acc_maj", "decision"), ("acct_consistent", "account")):
    print(f"\n{met} ({cond}), seed mean [min-max]\n| test | " + " | ".join(MIX) + " |\n|---|" + "---|" * len(MIX))
    avg = {m: [] for m in MIX}
    for t, (f, dom) in TESTS.items():
        if f not in J: continue
        row = []
        for mx in MIX:
            v = get(f, dom, ("" if f == "v1" else f + "-") + f"rm-{mx}-{cond}-e2", met)
            row.append("-" if not v else f"{v['mean']:.2f} [{v['min']:.2f}-{v['max']:.2f}] k={v['k']}")
            if v: avg[mx].append(v["mean"])
        print(f"| {t} | " + " | ".join(row) + " |")
    print("| mean of tests present | " + " | ".join(f"{sum(a)/len(a):.3f} ({len(a)})" if a else "-" for a in avg.values()) + " |")
