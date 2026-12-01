"""
Reads the real vs invented readout from evaluate.py JSON files, 1 per held-out domain. Each seed's score is the mean
of the domains' rates for the arm's explanation run, and R4 - M is a Welch t 95% CI over the 2 arms' per-seed scores
(with the family-clustered CI beside it when the JSON has --contrast-raw), read as better, equivalent or inconclusive.
Usage: python arms.py <json>... [--arms rm-r4 rm-mix] [--margin 3] [--guard 5] [--seeds 5]
       [--secondary | --heldout | --detail]
--secondary and --heldout add simulator scores with no readout, --detail prints 1 per-arm mean and sd table.
"""
import argparse
import json
import re
import statistics as st
from pathlib import Path

from scipy import stats

PRIMARY = "slice=unseen_family_train_vocab view=prose"
METRICS = {"joint": "joint success", "acc_maj": "accuracy", "expl_valid": "explanation correctness"}
SECONDARY = {"sim_dwrong": "simulator own - wrong-reason"}
HELDOUT = {"sim_delta": "simulator own - shuffled", "sim_acct": "simulator accuracy, own explanation",
           "bank_unchanged": 'always-"unchanged" accuracy'}
# --detail: metric -> label, plus every metric that starts with DETAIL_PRE
DETAIL = {"joint": "joint success", "acc_maj": "accuracy", "expl_valid": "explanation correct",
          "flip": "decisive edit: new answer matches the engine", "cf_pair_acc": "decisive edit: both answers right",
          "flip|correct": "decisive edit: new answer right, given the original was right",
          "invariance": "irrelevant edit: answer unchanged", "inv_pair_acc": "irrelevant edit: both answers right",
          "sim_acct|correct": "simulator, own explanation, decision right",
          "sim_acct|wrong": "simulator, own explanation, decision wrong",
          "sim_dwrong|correct": "own - wrong-reason, decision right",
          "sim_dwrong|wrong": "own - wrong-reason, decision wrong",
          "expl_valid|correct": "explanation correct, decision right",
          "expl_valid|wrong": "explanation correct, decision wrong",
          "acc_class[cannot determine]": '"cannot determine" right', "cd_said[deny]": "says deny instead",
          "cd_said[approve]": "says approve instead"}
DETAIL_PRE = "acc_class[cannot determine]["


def welch(x, y):
    """Returns (mean difference, lo, hi) of x - y in points with a Welch t 95% CI."""
    vx, vy = st.variance(x) / len(x), st.variance(y) / len(y)
    if vx + vy == 0:
        return st.mean(x) - st.mean(y), st.mean(x) - st.mean(y), st.mean(x) - st.mean(y)
    df = (vx + vy) ** 2 / (vx ** 2 / (len(x) - 1) + vy ** 2 / (len(y) - 1))
    d, h = st.mean(x) - st.mean(y), stats.t.ppf(0.975, df) * (vx + vy) ** 0.5
    return d, d - h, d + h


def main():
    """Prints the per-seed tables, the contrasts and the readout."""
    ap = argparse.ArgumentParser()
    ap.add_argument("json", nargs="+")
    ap.add_argument("--arms", nargs=2, default=["rm-r4", "rm-mix"], help="arm prefixes, the first minus the second")
    ap.add_argument("--margin", type=float, default=3.0, help="equivalence margin, points")
    ap.add_argument("--guard", type=float, default=5.0, help="largest accuracy loss the winner may not include")
    ap.add_argument("--seeds", type=int, default=5, help="registered seeds per arm; fewer marks the readout "
                    "preliminary")
    ap.add_argument("--secondary", action="store_true", help="adds the simulator own - wrong-reason gain, no "
                    "readout")
    ap.add_argument("--heldout", action="store_true", help="adds every simulator score, no readout")
    ap.add_argument("--detail", action="store_true", help="prints only the per-arm mean and sd table")
    a = ap.parse_args()
    ms = METRICS | (SECONDARY if a.secondary or a.heldout else {}) | (HELDOUT if a.heldout else {})
    v, fam, doms, commits, nn = {}, {}, [], set(), {}
    for f in a.json:
        j = json.loads(Path(f).read_text())
        commits.add(j["commit"])
        dom = Path(f).name.split("-")[0]
        doms.append(dom)
        for m, cs in j.get("contrasts", {}).get(PRIMARY, {}).items():
            for name, x in cs.items():
                if [re.sub(r"^.*?(rm-[a-z0-9]+)$", r"\1", y) for y in name.split(" - ")] == a.arms:
                    fam[m, dom] = x
        for c, g in j["conditions"].items():
            m = re.search(rf"({'|'.join(map(re.escape, a.arms))})-account-e\d+-s(\d+)$", c)
            if m and PRIMARY in g:
                for k in [k for k in g[PRIMARY] if k in DETAIL or k.startswith(DETAIL_PRE)] if a.detail else ms:
                    v[k, m[1], dom, int(m[2])] = 100 * g[PRIMARY][k]["mean"]
                    nn[k, m[1], dom] = nn.get((k, m[1], dom), 0) + g[PRIMARY][k]["n"]
    assert len(commits) == 1, f"JSONs come from several commits: {commits}"
    print(f"commit {commits.pop()}, arms {a.arms[0]} - {a.arms[1]}, held-out domains {', '.join(doms)}\n")
    seeds = {x: sorted({s for (k, y, _, s) in v if y == x and k == "joint"}) for x in a.arms}
    if a.detail:
        # a seed with no unit for a metric is left out of that cell's mean
        cols = [(x, d) for d in doms for x in a.arms]
        print("mean ± sd over seeds, points (units summed over seeds)\n\n| metric | " +
              " | ".join(f"{x} {d}" for x, d in cols) + " |\n|---|" + "---|" * len(cols))
        for k in list(DETAIL) + sorted({k for k, *_ in v if k.startswith(DETAIL_PRE)}):
            cs = [[v[k, x, d, s] for s in seeds[x] if (k, x, d, s) in v] for x, d in cols]
            print(f"| {DETAIL.get(k, k[len(DETAIL_PRE):-1])} | " + " | ".join(
                  f"{st.mean(c):.1f} ± {st.stdev(c) if len(c) > 1 else 0:.1f} ({nn[k, x, d]})" if c else ""
                  for c, (x, d) in zip(cs, cols)) + " |")
        return
    res = {}
    for k, lab in ms.items():
        print(f"## {lab}, per seed\n\n| arm | domain | " + " | ".join(f"s{s}" for s in range(5)) + " |\n|---|---|" +
              "---|" * 5)
        per = {}
        for x in a.arms:
            for d in doms:
                print(f"| {x} | {d} | " + " | ".join(f"{v[k, x, d, s]:.1f}" if (k, x, d, s) in v else "" for s in
                                                    range(5)) + " |")
            per[x] = [st.mean(v[k, x, d, s] for d in doms) for s in seeds[x]]
        for d in doms + ["equal-weight mean"]:
            xs = [per[x] if d not in doms else [v[k, x, d, s] for s in seeds[x]] for x in a.arms]
            res[k, d] = welch(*xs)
            print(f"\n{a.arms[0]} - {a.arms[1]}, {d}: {res[k, d][0]:+.1f} [{res[k, d][1]:+.1f}, {res[k, d][2]:+.1f}]"
                  f" ({len(xs[0])} vs {len(xs[1])} seeds)", end="")
            if (k, d) in fam:
                f = fam[k, d]
                print(f", family-clustered {100 * f['mean']:+.1f} [{100 * f['lo']:+.1f}, {100 * f['hi']:+.1f}]",
                      end="")
        print("\n")
    if a.secondary or a.heldout:
        return
    # a winner must clear 0 on joint success and keep its accuracy CI above a --guard loss
    d, lo, hi = res["joint", "equal-weight mean"]
    _, alo, ahi = res["acc_maj", "equal-weight mean"]
    win = a.arms[0] if lo > 0 else a.arms[1] if hi < 0 else None
    held = win and (alo if win == a.arms[0] else -ahi) > -a.guard
    read = (f"{win} better" if held else f"inconclusive ({win} leads on joint success but fails the accuracy "
            "guardrail)" if win else f"equivalent within {a.margin:g} points" if -a.margin < lo and hi < a.margin
            else "inconclusive")
    short = [f"{x} has {len(seeds[x])}" for x in a.arms if len(seeds[x]) < a.seeds]
    print(f"readout, joint success: {read}" + (f" (PRELIMINARY: registered {a.seeds} seeds per arm, " +
          ", ".join(short) + ")" if short else ""))


if __name__ == "__main__":
    main()
