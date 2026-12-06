"""
Rescores joint success on the held-out real domains with 2 citation conventions relaxed, to see how much of a model's
score rides on our format rather than its reasons (post hoc, Dec 5).
  IRS dependents: an explanation that leaves out the claim type (qualifying child or relative) also passes when adding
    the true claim type makes it valid.
  FMLA: a paraphrased leave reason counts as the value whose display name shares the most words with it, since the
    policy's long wording is often shortened, so a reason closest to a wrong value still fails.
Everything else is scored as in evaluate.py. Means over the runs of each group, with the seed range.
  python lenient.py dep <group>=<run>[+<run>],... [<group>=...]
  python lenient.py fmla <group>=<run>,... [<group>=...]
"""
import re
import sys

import engine
from evaluate import cited, load, parse, policy

STOP = {"a", "an", "the", "or", "and", "of", "to", "for", "with", "such", "as", "is", "who", "own", "employee", "s"}


def joint(recs, path, dom):
    """
    Returns (strict, relaxed) joint success in percent over the rows of run file(s) path ("a+b" pools 2 files),
    joint meaning the right decision with a valid explanation that names a binding rule unless it approves.
    """
    n = st = rl = 0
    for rp in path.split("+"):
        for r in load(rp):
            rec = recs.get(r["id"])
            if rec is None or r["sample"] != 0:
                continue
            n += 1
            p, g = parse(r.get("output") or ""), rec["gold"]
            if p["dec"] is None or p["dec"] != g["decision"] or g.get("uncertified"):
                continue
            pol = policy(rec)
            cit, asm, unm, rls = cited(rec, p, pol)
            bind = {k for k, t in g.get("rule_trace", {}).items() if t == "fail"} | set(g.get("needs_fact_for", ()))
            names = bool(bind & {x for _, _, x in p["relied"] if x})

            def ok(c, rl_):
                """Returns True when account c with rules rl_ passes the engine and the binding-rule check."""
                return (bool(engine.is_valid_justification(pol, rec["facts"], c, rl_, asm).get("valid")) and
                        not unm and (g["decision"] == "approve" or names))

            c2, r2 = dict(cit), {k: list(v) for k, v in rls.items()}
            if dom == "dep" and "claim_type" in rec["facts"] and "claim_type" not in c2:
                c2["claim_type"], r2["claim_type"] = rec["facts"]["claim_type"], []
            if dom == "fmla" and "reason" in c2 and c2["reason"] not in pol.dom.get("reason", ()):
                # the value whose display name shares the largest fraction of the cited words, ties left unmapped
                ws = lambda t: set(re.findall(r"[a-z]+", str(t).lower())) - STOP
                cw, nm = ws(c2["reason"]), pol.facts["reason"].get("names", {})
                sc = sorted(((len(cw & ws(t)) / max(len(cw), 1), x) for x, t in nm.items()), reverse=True)
                if sc and sc[0][0] > 0 and (len(sc) == 1 or sc[0][0] > sc[1][0]):
                    c2["reason"] = sc[0][1]
            s = ok(cit, rls)
            st, rl = st + s, rl + (s or ok(c2, r2))
    return 100 * st / n, 100 * rl / n


def main():
    """Prints strict and relaxed joint success per group: the mean over its runs and the range."""
    dom, groups = sys.argv[1], sys.argv[2:]
    data = ["data/dependent.jsonl", "data/dependent-x.jsonl"] if dom == "dep" else ["data/fmla.jsonl"]
    recs = {r["id"]: r for d in data for r in load(d)}
    print(f"| {dom} | runs | strict joint | relaxed joint |\n|---|---|---|---|")
    for gr in groups:
        name, runs = gr.split("=", 1)
        res = [joint(recs, p, dom) for p in runs.split(",")]
        st, rl = ([x[i] for x in res] for i in (0, 1))
        rng = lambda v: f"{sum(v) / len(v):.1f}" + (f" ({min(v):.1f}-{max(v):.1f})" if len(v) > 1 else "")
        print(f"| {name} | {len(res)} | {rng(st)} | {rng(rl)} |")


if __name__ == "__main__":
    main()
