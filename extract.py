"""Runs the extract-then-engine baseline: Gemini reads the case file and returns the facts as JSON, and the rule
engine decides on them and writes the 4-line answer. The run file has the ids of a reference run, so evaluate.py
scores it like any model run. It is a ceiling, not a fair contest, since gen.py kept only prose that this Gemini
model extracts correctly.
Usage: python extract.py --data D.jsonl --bank D.bank.jsonl --like runs/<ref>.jsonl --out runs/<out>.jsonl
       [--model gemini-3.5-flash-lite] [--vertex global] [--conc 16]
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import evaluate as ev
import gen
import infer


def main():
    """Answers every id of the reference run and writes the run file and its meta."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--bank", required=True, help="the edit bank, for the reference run's edited cases")
    ap.add_argument("--like", required=True, help="reference run: its sample-0 ids are the cases answered")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--vertex", default="global")
    ap.add_argument("--conc", type=int, default=16)
    a = ap.parse_args()
    recs = {r["id"]: r for r in ev.load(a.data)}
    recs |= ev.bank_recs(ev.load(a.bank), recs)
    ids = [r["id"] for r in ev.load(a.like) if r.get("sample", 0) == 0]
    gen.GEM.update(vertex=a.vertex, model=a.model, cache="data/.gemini_cache")

    def answer(i):
        """Returns the run row of case i: the engine's answer on the extracted facts, or an empty output on error."""
        rec, row = recs[i], {"id": i, "sample": 0, "seed": 0, "backend": "gemini+engine", "model": f"extract-{a.model}",
                "mode": "answer", "rep": 0, "finish": "stop"}
        dom = gen.load_domain(rec["domain"])
        try:
            raw = json.loads(gen.gemini_call(gen.fact_ask(dom) + rec["case_text"], json_out=True))
            facts = {n: v for n in dom["facts"] if (v := gen.fact_value(dom, n, raw.get(n))) is not None}
            g = gen.gold_for(gen.policy_for(rec), facts, i)
            return row | {"output": infer.format_target(rec | {"facts": facts, "gold": g}), "extracted": facts}
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            return row | {"output": "", "finish": "error", "error": f"{type(e).__name__}: {e}"}

    with ThreadPoolExecutor(a.conc) as ex:
        rows = list(ex.map(answer, ids))
    Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in rows))
    wrong = sum(r.get("extracted") != {n: v for n, v in recs[r["id"]]["facts"].items() if v is not None} for r in rows)
    meta = {"model": f"extract-{a.model}", "like": a.like, "rows": len(rows),
            "errors": sum(r["finish"] == "error" for r in rows), "cases_with_a_wrong_fact": wrong}
    Path(a.out).with_suffix(".meta.json").write_text(json.dumps(meta, indent=1))
    print(meta)


if __name__ == "__main__":
    main()
