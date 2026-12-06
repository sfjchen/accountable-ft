# accountable-ft

Jonathan Chen and Eitan Green, CS 224V fall 2026.

What we built: Qwen3.5-9B fine-tuned on eligibility rules (4 invented domains, 6 real ones), with labels and explanations from a rule engine. A frozen simulator that never sees the case reads the model's answer and an edit, and predicts the model's new answer. Paper: [paper/main.pdf](paper/main.pdf). Poster: [Google Slides](https://docs.google.com/presentation/d/1i7kE4FkqNIYatjKvQed9nHGFqtER-Hj3_XVbuF_Z2EE/edit?usp=sharing) and [paper/poster.pdf](paper/poster.pdf). 1-minute video, also our demo: [Google Drive](https://drive.google.com/file/d/1v_kbqastlsEKJ-g6a3phW-tfke8hh14r/view?usp=sharing).

## Results

| Test | Result |
|---|---|
| Invented rules, explanation training vs a matched decision-only control | The simulator predicts the model 9.9 points better [6.6, 13.1], at equal accuracy (0.976 vs 0.972). Valid explanations 0.771 vs 0.000 |
| Real rules never trained on (IRS dependents, planned in advance) | The gain is negative for every training mix (-7.9 to -3.1). The model changes its answer on 19% of the edits that should flip it |
| Real vs invented training domains, 5 runs each | Right decision with a valid explanation on 2 unseen real domains: +6.9 points [5.1, 8.6], to 22.3% (IRS dependents) and 13.4% (FMLA leave) |
| Invented rows added to the real ones | No gain: -1.2 points [-4.5, 2.2] |
| Reference points on the same cases | Untrained model 2.4% and 1.0%. Prompted Claude Opus 5.5: 34.5% and 34.7%, at 99% and 90% accuracy. Gemini extracts the facts and the rule engine decides: 87.7% and 85.2% |

- Explanation training gives reasons that predict the model where the model has learned the rules.
- A result on invented rules is not evidence about real ones.
- For real rules, train on real rules. Fine-tuning alone still reaches a sixth to a quarter of a solver pipeline.
- Prompted zero-shot, Claude Opus 5.5 decides 90-99% of cases right but cites a valid reason on about a third, mostly by breaking 2 conventions of our format. Relaxing them lifts Opus to 46-62% and keeps R4 ahead of invented-trained M.

Evals (labels from `bash score.sh list`), in row order: `v1-gemini`, `dependent-grid-gemini` and `dependent-errors`, `arms-readout`, `r4i-readout`, `dependent-pool-base`, `fmla-base`, `dependent-pool-opus`, `fmla-opus`, `dependent-lenient`, `fmla-lenient`, `dependent-pool-xe`, `fmla-xe`. Every other result, control and limit is in the paper and [DECISIONS.md](DECISIONS.md).

## Files

- `engine.py` rule engine, `gen.py` data generator, `domains/` policies.
- `infer.py` model runner and simulator passes, `evaluate.py` metrics and CIs, `train.py` LoRA SFT with the matched loss.
- `cluster.sh`, `score.sh`, `sim.sh`, `resim.py` (simulator reruns) jobs, `errors.py`, `lenient.py` (joint success with 2 citation conventions relaxed), `seeds.py` (grid gains seed by seed), `arms.py` (real vs invented readout) analyses, `extract.py` (extract-then-engine ceiling), `tests/test_all.py`.
- `probe.py` (prior-conflict test files), `faith.py` (engine-scored faithfulness) and `analysis/` (Eitan's tables for them, which read the `data/*-pc.jsonl` files unzipped), the claim probes in DECISIONS.
- `demo.py` replay of 1 committed case. `runs/` outputs, `data/` datasets. Commands in [OPS.md](OPS.md).
- `paper/`: the paper (`main.pdf`), poster (`poster.pdf`), 1-minute video script, which is also our demo (`video.md`), and the results note for our mentor (`mentor.pdf`). Each builds with `tectonic <name>.tex` from `paper/`.
