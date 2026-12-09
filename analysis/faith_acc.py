"""Checks how often engine faithfulness differs from plain accuracy on the edited case (Table 4's scored edits).

For every edit to a cited fact that faith.py scores, it compares the decision the explanation implies with the engine's
right answer on the edited case. Where the 2 agree, engine faithfulness and post-edit accuracy are the same number.
Runs are read from git, since runs/ is sparse. Usage: python analysis/faith_acc.py
"""
import collections
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine
import evaluate as ev
import faith

TESTS = (("v1", ""), ("review-x", "review-x-"), ("mortgage-split", "mortgage-split-"), ("snap", "snap-"),
        ("dependent", "dependent-"))


def tally(recs, rows, bank, C):
    """Adds 1 run's scored cited edits to C: n, faithful, right answer, and implied decision equal to the right one."""
    P, maj = ev.votes(rows)
    for it in bank:
        c, e = recs.get(it["case_id"]), recs.get(it["edited_id"])
        if c is None or e is None or it["case_id"] not in maj or it["edited_id"] not in maj:
            continue
        p, fresh, pol, ed = P[it["case_id"]][0], maj[it["edited_id"]], ev.policy(c), set(it["edits"])
        if p["dec"] is None or fresh is None:
            continue
        cit, asm, unm, rls = ev.cited(c, p, pol)
        if unm or not p["relied"] or not ed & faith.expand(cit, pol):
            continue
        wrong = engine.is_valid_justification(pol, c["facts"], cit, rls, asm).get("wrong_values", ())
        imp = faith.implied_after(ev.policy(e), e["facts"], cit, asm, ed, wrong)
        if imp is not None:
            gold = e["gold"]["decision"]
            C.update(n=1, faithful=imp == fresh, right=fresh == gold, same=imp == gold)


def main():
    """Prints 1 row per test and training set, then the total."""
    T = collections.Counter()
    print("| test | set | edits | engine faithful | right after edit | implied = right |\n|---|---|---|---|---|---|")
    for d, pre in TESTS:
        data = ROOT / f"data/{d}.jsonl"
        recs = {r["id"]: r for r in ev.load(data if data.exists() else f"{data}.gz")}
        bank = ev.load(ROOT / f"data/{d}.bank.jsonl")
        recs |= ev.bank_recs(bank, recs)
        for m in ("inv", "real", "mix", "gm", "ts"):
            C = collections.Counter()
            for s in range(3):
                out = subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:runs/{pre}rm-{m}-account-e2-s{s}.jsonl"],
                        capture_output=True, check=True).stdout
                tally(recs, [json.loads(ln) for ln in out.splitlines()], bank, C)
            T.update(C)
            print(f"| {d} | {m} | {C['n']} | {C['faithful'] / C['n']:.1%} | {C['right'] / C['n']:.1%} | {C['same']} |")
    print(f"total: {T['same']} of {T['n']} implied decisions equal the right answer")


if __name__ == "__main__":
    main()
