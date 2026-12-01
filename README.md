# accountable-ft

Jonathan Chen and Eitan Green, CS 224V fall 2026. Design, every cited result and the limits in [DECISIONS.md](DECISIONS.md), stack, clusters and commands in [OPS.md](OPS.md).

## Enhancing Accountability of Models via Fine-tuning

The project as the course lists it:

> **Question:** Can fine-tuning make a model’s stated reasons and assumptions actually determine its decisions?
>
> **Motivation:** A model may give a convincing explanation without relying on it to reach its answer. This makes it hard to tell whether the decision follows the stated rules, what the model assumed, or what would change the outcome. We want models whose decisions respond predictably when a decisive fact, assumption, or policy changes.
>
> **Project:** Build training examples that pair a decision problem with a rule or policy, the relevant facts, and controlled changes to one fact or assumption. Fine-tune an open model to produce both a decision and an account of the reasons that determine it. Evaluate whether its decision changes when a stated decisive condition changes, stays stable when irrelevant details change, and accurately reports the assumptions it used. Begin with tasks where the correct outcome can be checked automatically.

What we built: Qwen3.5-9B fine-tuned on eligibility rules (4 invented domains, 6 real ones), with labels and explanations from a rule engine. A frozen simulator that never sees the case reads the model's answer and an edit, and predicts the model's new answer. Paper: [paper/main.pdf](paper/main.pdf). Poster: [paper/poster.pdf](paper/poster.pdf).

## Results

| Test | Result |
|---|---|
| Invented rules, explanation training vs a matched decision-only control | The simulator predicts the model 9.9 points better [6.6, 13.1], at equal accuracy (0.976 vs 0.972). Valid explanations 0.773 vs 0.000 |
| Real rules never trained on (IRS dependents, planned in advance) | The gain is negative for every training mix (-7.9 to -3.1). The model changes its answer on 19% of the edits that should flip it |
| Real vs invented training domains, 5 runs each | Right decision with a valid explanation on 2 unseen real domains: +6.9 points [5.1, 8.6], to 22.5% (IRS dependents) and 13.4% (FMLA leave) |
| Invented rows added to the real ones | No gain: -1.2 points [-4.5, 2.1] |
| Reference points on the same cases | Untrained model 2.4% and 1.0%. Gemini extracts the facts and the rule engine decides: 87.7% and 85.2% |

- Explanation training gives reasons that predict the model where the model has learned the rules.
- A result on invented rules is not evidence about real ones.
- For real rules, train on real rules. Fine-tuning alone still reaches a sixth to a quarter of a solver pipeline.

Evals (labels from `bash score.sh list`), in row order: `v1-gemini`, `dependent-grid-gemini` and `dependent-errors`, `arms-readout`, `r4i-readout`, `dependent-pool-base`, `fmla-base`, `dependent-pool-xe`, `fmla-xe`. Every other result, control and limit is in the paper and [DECISIONS.md](DECISIONS.md).

## Demo

No GPU or API key needed, about 3 minutes on a laptop (Python 3.12). A checkout takes 6.8 GB, mostly `runs/`. It rescores and replays committed model answers with the rule engine.

1. Install: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. Check the engine against brute-force enumeration: `.venv/bin/python -m pytest -q` (40 tests, of which the 3 training tests skip without `torch` and `transformers`)
3. Unpack the IRS dependents cases: `gunzip -k data/dependent.jsonl.gz`
4. Score 2 fine-tuned models on them, real-only (R4) and mixed (M), seed 0: `.venv/bin/python evaluate.py runs/dependent-rm-r4-account-e2-s0.jsonl runs/dependent-rm-mix-account-e2-s0.jsonl --data data/dependent.jsonl --bank data/dependent.bank.jsonl --json /tmp/demo-eval.json`

5. Replay 1 case end to end: `.venv/bin/python demo.py` (`--pick 81` for another, `--list` for all 258). `--step` shows 1 step per screen for presenting, and [paper/demo.mp4](paper/demo.mp4) is a 1-minute recording of it (`vhs paper/demo.tape` re-records)

Step 4 prints, per model, accuracy (`acc_maj`), explanation validity (`expl_valid`), joint success (`joint`) and, for the mixed model, the simulator scores from its committed Gemini passes. Step 5 calls no model. It prints a policy and case, the mixed model's stored answer, the engine's check of it, an edit, the simulator's stored prediction from the explanation alone and the model's stored answer on the edited case. The default case shows the failure the paper reports (the model cites a citizenship rule and misses its adoption exception), and `--pick 81` one where the simulator predicts a changed answer. Training, new answers and simulator passes need a GPU or Vertex access, with commands in [OPS.md](OPS.md).

## Files

- `engine.py` rule engine, `gen.py` data generator, `domains/` policies.
- `infer.py` model runner and simulator passes, `evaluate.py` metrics and CIs, `train.py` LoRA SFT with the matched loss.
- `cluster.sh`, `score.sh`, `sim.sh`, `resim.py` (simulator reruns) jobs, `errors.py`, `seeds.py` (grid gains seed by seed), `arms.py` (real vs invented readout) analyses, `extract.py` (extract-then-engine ceiling), `tests/test_all.py`.
- `probe.py` (prior-conflict test files) and `faith.py` (engine-scored faithfulness), the claim probes in DECISIONS.
- `demo.py` replay of 1 committed case. `runs/` outputs, `data/` datasets. Commands in [OPS.md](OPS.md).
- `paper/`: the paper (`main.pdf`), poster (`poster.pdf`), 60-second talk and demo narration (`video.md`), demo recording (`demo.mp4`) and the results note for our mentor (`mentor.pdf`). Each builds with `tectonic <name>.tex` from `paper/`.
