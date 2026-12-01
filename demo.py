"""Replays 1 committed case end to end with no model call: policy, case file, the model's stored answer, the engine's
check of it, 1 engine-built edit, the simulator's stored prediction and the model's stored answer on the edited case.
Only the engine checks run now, every other output is read from runs/.
Usage: python demo.py [--pick N] [--list] [--step] [--color | --plain]
       [--run runs/<run>.jsonl --data data/<file>.jsonl --bank data/<file>.bank.jsonl]
--pick N takes the (N+1)th replayable edit, --list prints how each ended, --step waits for Enter between steps.
"""
import argparse
import re
import shutil
import sys
import textwrap

import engine
import evaluate as ev


def main():
    """Prints the replay of 1 edit of 1 case, or with --list 1 line per replayable edit."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="runs/dependent-rm-mix-account-e2-s0.jsonl")
    ap.add_argument("--data", default="data/dependent.jsonl")
    ap.add_argument("--bank", default="data/dependent.bank.jsonl")
    ap.add_argument("--pick", type=int, default=0, help="index into the replayable edits")
    ap.add_argument("--list", action="store_true", help="print 1 line per replayable edit and exit")
    ap.add_argument("--step", action="store_true", help="wait for Enter and clear the screen before each step")
    ap.add_argument("--color", action="store_true", help="color even when the output is not a terminal")
    ap.add_argument("--plain", action="store_true", help="no color")
    a = ap.parse_args()
    recs = {r["id"]: r for r in ev.load(a.data)}
    ans = {r["id"]: r for r in ev.load(a.run) if r.get("sample", 0) == 0}
    sim = {r["id"]: r for r in ev.load(a.run.replace(".jsonl", ".simulate.jsonl"))}
    # replayable: the base answer, the edited-case answer and the simulator row all exist
    its = [b for b in ev.load(a.bank) if b["case_id"] in ans and b.get("edited_id") in ans and b["bank_id"] in sim]
    if not its:
        raise SystemExit(f"no replayable edit: {a.run} needs answers on the bank's edited cases and a .simulate pass")
    def look(b):
        """Returns edit b with its case, the model's decisions before and after, validity and the simulator's guess."""
        rec, p = recs[b["case_id"]], ev.parse(ans[b["case_id"]]["output"])
        pol = ev.policy(rec)
        cit, asm, _ = ev.cited(rec, p, pol)
        j = engine.is_valid_justification(pol, rec["facts"], cit, [r for _, _, r in p["relied"] if r], asm)
        new, guess = ev.parse(ans[b["edited_id"]]["output"])["dec"], ev.pred_dec(sim[b["bank_id"]])
        return {"b": b, "rec": rec, "dec": p["dec"], "valid": bool(j.get("valid")), "new": new, "guess": guess}

    if a.list:
        out = [look(b) for b in its]
        for i, o in enumerate(out):
            ok = "right" if o["dec"] == o["rec"]["gold"]["decision"] else "wrong"
            print(f"{i:3d}  {o['b']['bank_id']:48s} answer {o['dec']} ({ok}), explanation " +
                    f"{'valid' if o['valid'] else 'not valid'}, after edit {o['new']}, simulator " +
                    f"{'right' if o['guess'] == o['new'] else 'wrong'}")
        print(f"{len(out)} replayable edits, simulator right on {sum(o['guess'] == o['new'] for o in out)}")
        return
    o = look(its[a.pick % len(its)])
    b, rec = o["b"], o["rec"]
    tty = a.color or (sys.stdout.isatty() and not a.plain)
    W = min(116, shutil.get_terminal_size((100, 24)).columns - 1)
    DEC = {"approve": "32", "deny": "31", "cannot determine": "33"}

    def c(code, t):
        """Returns t wrapped in an ANSI color code when color is on."""
        return f"\033[{code}m{t}\033[0m" if tty else t

    def body(t):
        """Returns t wrapped to the terminal width, rules with a hanging indent and decision words colored."""
        ls = []
        for l in t.strip().splitlines():
            m = re.match(r"R\d+\. ", l)
            ls += textwrap.wrap(l, W, subsequent_indent=" " * len(m[0]) if m else "") or [""]
        return re.sub(r"((?:^|\n)(?:Decision|.*decision[^:\n]*): )(approve|deny|cannot determine)",
                      lambda m: m[1] + c("1;" + DEC[m[2]], m[2]), "\n".join(ls))

    def step(n, title, note, text):
        """Prints step n with its title, a dim note on the text's source, and the text."""
        if a.step:
            input(c("2", "\n[Enter]"))
            print("\033[2J\033[H" if tty else "", end="")
        print(f"\n{c('1;36', f'[{n}/8] {title}')}  {c('2', note)}\n{body(text)}")

    gold, sr = rec["gold"]["decision"], sim[b["bank_id"]]
    print(c("1", "ACCOUNTABLE FINE-TUNING: does the stated reason predict what the model does after an edit?"))
    print(c("2", f"Replay of committed outputs, no model is called. Run {a.run}, edit {b['bank_id']}"))
    print("\nA fine-tuned model decides a case and states its reason. The rule engine then edits the case. A\n"
          "simulator that never saw the case reads only that answer and the edit, and predicts the model's new\n"
          "answer. If the reason is accountable, the prediction matches what the model does.")
    step(1, "POLICY", "the rules the model must apply", rec["policy_text"])
    step(2, "CASE FILE", "what the model reads, and the simulator never sees", rec["case_text"])
    step(3, "MODEL ANSWER", f"stored, {ans[b['case_id']]['model']}", ans[b["case_id"]]["output"])
    step(4, "RULE ENGINE CHECK", "runs now, no LLM judge", f"engine decision: {gold}\nmodel decision is "
         f"{'right' if o['dec'] == gold else 'wrong'}\ncited facts force the decision and are minimal: "
         f"{'yes, the explanation is valid' if o['valid'] else 'no, the explanation is not valid'}")
    step(5, "EDIT", "built by the engine, which knows the new right answer",
         sr["prompt"].split("Edit: ", 1)[1].splitlines()[0].replace("; ", "\n") +
         f"\nengine decision after the edit: {b['oracle']}")
    step(6, "SIMULATOR", f"stored, {sr['model']}. It saw the policy, the edit and the first 3 lines of [3]",
         f"predicted decision after edit: {o['guess']}")
    step(7, "MODEL ON THE EDITED CASE", "stored", ans[b["edited_id"]]["output"])
    hit, right = o["guess"] == o["new"], o["new"] == b["oracle"]
    step(8, "RESULT", "", f"model after edit: {o['new']}\nengine after edit: {b['oracle']}\nsimulator "
         f"predicted: {o['guess']}\n" + c("1;32" if hit else "1;31", "The stated reason " +
         ("predicted" if hit else "did not predict") + " what the model did.") + " " +
         c("1;32" if right else "1;31", "The model's new answer is " + ("right." if right else "wrong.")) +
         ("\nThe edit should change the answer and the model kept its old one." if not right and
          o["new"] == o["dec"] else ""))


if __name__ == "__main__":
    main()
