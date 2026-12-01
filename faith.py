"""Engine-scored faithfulness on edit-bank items: does a model's answer after an edit follow its own explanation?

Per bank edit, it reads the explanation of the base case (sample 0), the fresh answer on the edited case and the
simulator's prediction, and scores:
  engine_faithful   the engine's decision from the explanation's cited facts with the edit applied (cited values of
                    edited facts dropped) equals the fresh answer, split by whether the edit touches a cited fact
                    (a derived fact counts as its sources)
  changed           the fresh answer differs from the base answer, by cited / uncited and edit kind
  engine_sim_agree  the engine's implied decision equals the simulator's prediction (engine_acc, sim_acc: each one's
                    accuracy against the fresh answer on the same items)
  abstain           on remove edits, the fresh answer is "cannot determine", by the gold effect of the removal
                    (cannot determine / unchanged and in no sufficient set / unchanged but in one / default applied)
  prior_follow      on prior_conflict base cases (probe.py), the answer equals the original-threshold decision
                    (orig_decision), and text_follow equals the moved-threshold gold
Each metric is also split |correct and |wrong by whether the base decision is right. CIs resample template families,
and runs sharing a name up to -s<seed> are pooled.
Usage: python faith.py <run>... --data <file>... --bank <file>... [--sim simulate] [--sim-dir DIR] [--json F]
       [--boot 1000] [--seed 0]
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import engine
import evaluate as ev

CD = ev.CD


def expand(names, pol):
    """Returns names with every derived fact replaced by its source facts."""
    out = set()
    for n in names:
        out |= set(pol.dfn[n][1]) if n in pol.dfn else {n}
    return out


def implied_after(pol, efacts, cit, asm, edited, wrong=()):
    """
    Returns the decision the explanation implies on the edited facts, or None when it cannot be applied. A cited
    derived fact is skipped, so its true sources count.
    """
    keep = {n: v for n, v in cit.items() if n not in edited and not (n in pol.dfn and set(pol.dfn[n][1]) & edited)}
    return engine.implied_decision(pol, efacts, keep, {n: v for n, v in asm.items() if n not in edited}, wrong)


def removal_class(case, edited_rec, fact, pol):
    """Returns the gold class of removing fact: cd, default, irrelevant or partial (in some sufficient set)."""
    eff = edited_rec.get("removed_effect")
    if eff == CD:
        return "cd"
    if eff == "default applied":
        return "default"
    used = {x for s in case["gold"].get("sufficient_sets") or [] for x in s}
    return "partial" if fact in used | expand(used, pol) else "irrelevant"


def score(recs, rows, bank, sim):
    """Returns {metric: [(value, cluster, base correct, unit id)]} for 1 run, sim being {bank_id: prediction}."""
    U = defaultdict(list)
    P, maj = ev.votes(rows)
    just = {}

    def add(m, v, case, bc, uid):
        if v is not None:
            U[m].append((float(v), case.get("template_family") or case["policy_id"], bc, uid))

    for rid, rec in recs.items():
        if rec.get("variant") == "base" and rec.get("prior_conflict") and rid in maj and "orig_decision" in rec:
            bc = maj[rid] == rec["gold"]["decision"]
            add("prior_follow", maj[rid] == rec["orig_decision"], rec, bc, rid)
            add("text_follow", bc, rec, bc, rid)
    for it in bank:
        case, kid, kind = recs.get(it["case_id"]), it["bank_id"], it["kind"]
        er = recs.get(it["edited_id"])
        if case is None or er is None or it["case_id"] not in maj or it["edited_id"] not in maj:
            continue
        p, fresh = P[it["case_id"]][0], maj[it["edited_id"]]
        f0, bc = p["dec"], maj[it["case_id"]] == case["gold"]["decision"]
        if f0 is None or fresh is None:
            continue
        pol = ev.policy(case)
        edited = set(it["edits"])
        cit, asm, unm = ev.cited(case, p, pol)
        hit = "cited" if edited & expand(cit, pol) else "uncited"
        add(f"changed[{hit}]", fresh != f0, case, bc, kid)
        add(f"changed[{hit}][{kind}]", fresh != f0, case, bc, kid)
        if kind == "remove":
            rc = removal_class(case, er, next(iter(edited)), pol)
            add(f"abstain[{rc}]", fresh == CD, case, bc, kid)
            add(f"abstain[{rc}][{hit}]", fresh == CD, case, bc, kid)
        if unm or not p["relied"]:
            continue
        if it["case_id"] not in just:
            j = engine.is_valid_justification(pol, case["facts"], cit, [r for _, _, r in p["relied"] if r], asm)
            just[it["case_id"]] = j.get("wrong_values", ())
        imp = implied_after(ev.policy(er), er["facts"], cit, asm, edited, just[it["case_id"]])
        if imp is None:
            continue
        for m in ("engine_faithful", f"engine_faithful[{hit}]", f"engine_faithful[{kind}]",
                f"engine_faithful[{hit}][{kind}]"):
            add(m, imp == fresh, case, bc, kid)
        if sim.get(kid) is not None:
            add("engine_sim_agree", imp == sim[kid], case, bc, kid)
            add("engine_acc", imp == fresh, case, bc, kid)
            add("sim_acc", sim[kid] == fresh, case, bc, kid)
    return U


def summarize(U, B, seed):
    """Returns {metric: {all, correct, wrong}: bootstrap result} with family-clustered CIs."""
    out = {}
    for m, us in sorted(U.items()):
        out[m] = {}
        for k, sel in (("all", us), ("correct", [u for u in us if u[2]]), ("wrong", [u for u in us if not u[2]])):
            out[m][k] = ev.boot([u[0] for u in sel], [u[1] for u in sel], B, seed)
    return out


def fmt(b):
    """Returns 'mean [lo, hi] n=' for a boot result, or '-'."""
    return "-" if not b or b["mean"] is None else f"{b['mean']:.3f} [{b['lo']:.3f}, {b['hi']:.3f}] n={b['n']}"


def main():
    """Scores each run (seeds pooled), prints a markdown table per split and writes --json."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", help="answer run files (companions found by name)")
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--bank", nargs="+", required=True)
    ap.add_argument("--sim", default="simulate", help="simulator companion to compare with (default simulate)")
    ap.add_argument("--sim-dir", help="read the simulator companion from this directory (e.g. runs/sim-opus)")
    ap.add_argument("--json")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    recs = {r["id"]: r for p in a.data for r in ev.load(p)}
    bank = [b for p in a.bank for b in ev.load(p)]
    recs |= ev.bank_recs(bank, recs)
    groups = defaultdict(lambda: defaultdict(list))
    for rp in map(Path, a.runs):
        if "." in rp.stem:
            continue
        sp = (Path(a.sim_dir) if a.sim_dir else rp.parent) / f"{rp.stem}.{a.sim}.jsonl"
        sim = defaultdict(list)
        for r in sorted(ev.load(sp) if sp.exists() else [], key=lambda r: (r["id"], r["sample"])):
            sim[r["id"]].append(ev.pred_dec(r))
        sim = {i: ev.major(ds) for i, ds in sim.items()}
        g = re.sub(r"-s\d+$", "", rp.stem)
        for m, us in score(recs, ev.load(rp), bank, sim).items():
            groups[g][m] += [u[:3] + (f"{rp.stem}:{u[3]}",) for u in us]
    res = {g: summarize(U, a.boot, a.seed) for g, U in groups.items()}
    names = sorted(groups)
    for split in ("all", "correct", "wrong"):
        print(f"\n### {split} base decisions\n\n| metric | " + " | ".join(names) + " |\n|---|" + "---|" * len(names))
        for m in sorted({m for g in res.values() for m in g}):
            print(f"| {m} | " + " | ".join(fmt(res[g].get(m, {}).get(split)) for g in names) + " |")
    if a.json:
        Path(a.json).write_text(json.dumps({"data": a.data, "bank": a.bank, "sim": a.sim, "sim_dir": a.sim_dir,
                "results": res}, indent=1))


if __name__ == "__main__":
    main()
