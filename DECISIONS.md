# Decisions and results

Design, every result the report cites with its eval, and the limits. Short guide in [README.md](README.md), commands and clusters in [OPS.md](OPS.md). Each result names its eval, a label from `bash score.sh list` that `bash score.sh run <i>` reruns. Simulator numbers use the fixed prompts (see Corrections). Opus was rerun on the grid only.

## Question and claims

- Question: can fine-tuning make a model's stated reasons predict what it does when the facts change?
- Claim 1: on invented rule domains, training on engine-verified explanations makes explanations case-specific and predictive of the model's own post-edit answer, beyond a matched decision-only control, with accuracy non-inferior on the training-domain test (v1).
- Claim 2: for real-rule use, real training domains beat invented ones of matched structure on held-out real rules, on joint decision and explanation correctness and on accuracy (registered arms test).
- Not claimed:
  - That explanations are how the model computes (needs interpretability tools), or that they reveal the model's errors (the check ran before the simulator prompt fix, not rerun).
  - Transfer of the simulatability gain to held-out real rules (the registered grid test failed), or anything about real clinical, legal or lending use.

## Design

- Invented policy domains with exact labels. A Python rule engine gives the correct decision, every minimal sufficient set of facts, the minimal flip and "cannot determine" witnesses. Brute-force enumeration in the tests cross-checks it. Real domains use the same schema with real thresholds, so priors can pull against the text.
- Model: Qwen3.5-9B, LoRA, explanation SFT vs decision-only SFT on the same cases, prompts and target sequences. Decision-only zeroes the explanation tokens in the loss. Loss = mean decision-token loss + λ x mean explanation-token loss, so decision tokens carry equal weight in both. Decision comes first in the target.
- Split by rule family, so test policies are new combinations and thresholds. Every rule shape also appears in training, so "unseen family" is threshold-and-combination transfer. Permit (a whole invented domain never trained on) is the vocabulary transfer test.
- Explanation format, 4 lines: Decision, Policy support (cited facts and rules), Assumptions (defaults used), Smallest change that would reverse it. "Valid" = the engine certifies the cited set as sufficient and minimal.
- Simulator, no LLM judge: a frozen model (Gemini 3.5 Flash-Lite, Claude Opus 5.5 as the 2nd family on the grid) sees the policy, the model's decision, its explanation and an edit, never the case, and predicts the model's fresh post-edit decision.
- Edit set (`infer.py --mode bank`): engine-built, 40% flip, 30% should not, 15% remove a fact, 15% reveal one. Flip edits differ from the correct smallest change, so none can be memorized.
- Statistics: 3 training seeds (5 for the arms tests), 95% bootstrap CIs clustered by rule family, paired on shared items, Holm across the 3 mix contrasts per test, greedy decoding, epoch 2 fixed before any explanation metric was read. Every simulator number sits next to an always-"unchanged" baseline.

Metrics:
- accuracy - decision matches the engine, 3 classes (approve, deny, cannot determine)
- explanation validity (correctness) - cited facts, rules and defaults form a valid justification
- `joint` - decision right, explanation engine-valid, and at least 1 binding rule cited when it denies or cannot determine
- simulatability gain - simulator accuracy, own explanation minus another case's explanation under the same policy (own Decision line kept)
- own minus wrong - own explanation minus a wrong-reason explanation (same decision, format, length, true but non-binding facts)

| domain | kind | facts / rule types / defaults | role |
|---|---|---|---|
| grant, trial, review | invented | 12-16 / 11-13 / 4-6 | train (round 1, grid, arms M), review held out from the grid |
| permit | invented | 12 / 8 / 3 | held out from every run |
| mortgage | real, Fannie Mae and FHFA 2026 | 17 / 11 / 7 | held out (round 1), trained (round 2, grid, both arms) |
| SNAP | real, FY2027 rules | 20 / 11 / 8 | trained (grid, both arms) |
| IRS dependent | real, tax year 2026 | 22 / 11 / 8 | held out from every run |
| Medicaid, WIC | real, expansion adults 2027, WIC 2026-27 | 19 / 9 / 9, 14 / 9 / 6 | trained (arms R4) |
| FMLA leave | real, FMLA and DOL rules | 23 / 12 / 12 | held out from every run |

- v1: about 5,000 cases, 3 views (table, prose, prose with derived facts), 72 unseen families (1,513 prose items) and 60 permit families. Prose by Gemini, with an extraction check that drops prose distorting a fact. Audit: engine labels sound on all 205 checked "cannot determine" pairs, and 222 items with lossy "cannot determine" prose are dropped at export.
- Before training (150-case pilots, evals `*-lite`, Nov 9): Gemini 0.77 and Qwen3.5-9B 0.60 accuracy, 0 of 97 "cannot determine" right for both, validity 0.22 and 0.07. 298 of 305 wrong Qwen answers contradict their own explanation: facts read right, rules applied wrong.

## Registered tests

### Round 1: grant, trial, review (claim 1)
Qwen3.5-9B LoRA, 3 seeds, epoch 2, means over seeds. Paired = explanation minus decision-only, seed by seed (evals `v1-gemini`, `mortgage-gemini`).

| v1 unseen families | explanation SFT | decision-only | prompted base | paired |
|---|---|---|---|---|
| accuracy | 0.976 | 0.972 | 0.627 | 0.004 [-0.008, 0.016] |
| explanation validity | 0.773 | 0.000 | 0.067 | 0.773 [0.746, 0.797] |
| decision follows own explanation | 0.968 | | 0.550 | |
| simulatability gain, Gemini | 0.115 | 0.016 | -0.008 | 0.099 [0.066, 0.131] |
| always-"unchanged" baseline | 0.412 | 0.425 | 0.856 | |

- Both SFT conditions fix the base model's failure modes (accuracy 0.63 to 0.97, "cannot determine" 0 to 0.95), so accuracy comes from the shared data and the explanation loss adds predictiveness on top. Gain is 0.09-0.14 in each of the 3 domains (paired +12.8 grant, +8.6 trial, +7.5 review, each CI clear of 0).
- Mortgage (never trained on): validity 0.374, accuracy +0.014 [-0.020, 0.049], gain +0.008 [-0.036, 0.050].
- Explanation vs none, Gemini on v1: 0.684 own, 0.569 shuffled, 0.389 none.
- Permit (never trained on, eval `permit-gemini`): gain +9.9 [6.6, 12.9], validity 43% vs 0, accuracy 93.0% vs 94.6% (-1.6 [-3.5, 0.5]), base 70.4%.
- Controls, because decision-only prints unlearned placeholder lines, so the paired gap partly compares well-formed with malformed lines:
  - Wrong-reason (`infer.py --wrong-accounts`): own minus wrong +7.9 on v1 (seeds 7.9, 6.8, 8.9, each CI clear of 0), +10.7 on answer-changing edits. Mortgage +2.1 (seeds 2.4, 2.8, 1.0, each CI covers 0) of a 2.6 gain, wrong minus shuffled +0.5. The invented-test gain needs the right reason. The mortgage gain is too small for the control to read.
  - Prompted explanation (`--mode explain`, evals `v1-peB-gemini`, `mortgage-split-peB-gemini`): the base model writes explanation lines for the SFT model's fixed decision. Trained minus prompted: v1 +4.3 [1.2, 7.5], mortgage -0.8 [-5.4, 3.6]. The edge sits on answer-changing edits (v1 +10.6 [6.0, 15.7]). Prompted lines are 1.7x longer and cite distractors 75% of the time (13% trained).

### Row-matched grid (pre-registered Nov 12)
- 3 mixes at 3,600 train rows, equal share per domain: `rm-inv` grant + trial, `rm-real` mortgage + SNAP, `rm-mix` all 4. 2 conditions x 3 seeds = 18 runs. Tests: unseen families of the 4 training domains, plus review and IRS dependent, both held out from every mix. Evals `<test>-grid-{gemini,opus}[-raw]`, IRS dependent Gemini `dependent-grid-gemini`.
- Registered main score, paired Gemini gain on IRS dependent: failed. inv -7.9 [-11.2, -4.4], real -4.3 [-9.0, 0.3], mix -3.1 [-8.5, 2.0]. The predicted order (mix >= real > inv) holds for point estimates only, no contrast clears Holm. Opus -1.9 / +0.3 / +2.5, no CI clear of 0. The review prediction also failed (Gemini +1.1 / +4.5 / +2.5, every CI crosses 0).
- Explanation correctness, all 18 paired contrasts (explanation vs decision-only) clear Holm: each specialist is best on its own kind (the other trails by 17-47 points), mix is best on review and within 2-8 points elsewhere. Mix accuracy matches or beats decision-only on every test (up to +6.5 on IRS dependent).
- Gain by test, Gemini (inv / real / mix): grant 8.0 / 3.3 / 5.5, trial 8.0 / 3.3 / 5.2, review 1.1 / 4.5 / 2.4, mortgage 0.1 / 3.9 / 6.2, SNAP 2.8 / 2.0 / 3.9. Averaged over the 6 tests by seed, mixed is higher in 8 of 9 seed pairs under Gemini (mix 4.1 / 3.5 / 2.6, real 0.5 / 3.4 / 2.5) and 7 of 9 under Opus (7.6 / 5.3 / 5.7 vs 5.0 / 4.2 / 6.7).
- Not more data (eval `grid-seeds`): every mix has 3,600 rows, 266-270 root cases and the same steps. Mixed has 2x the families (120 vs 60) at half the rows per domain, so the open confound is diversity vs per-domain dose.
- Mean over all 6 tests, inv / real / mix: correctness 39.8% / 40.2% / 49.4%, accuracy 78.2% / 79.8% / 87.1%. Over the 3 real-rule tests (mortgage, SNAP, IRS dependent): correctness 18.9% / 44.1% / 39.7%, accuracy 67.4% / 82.9% / 84.1% (eval `grid-seeds`). Mixed beats real-only on invented tests (correctness +11 to +29) and trails it by 3-6 points on each real test (point estimates, SNAP and IRS dependent CIs cover 0).
- Pick: mixed for a benchmark that weights invented and real rules equally. For real-rule use, real domains. Neither changes gain.

### Real vs invented for real-rule use (registered Nov 24, before any R4 run or FMLA answer)
- Question: when the target is real rules, does a real domain beat an invented one at matched structure? The grid could not say, since real-only had 60 families and mixed 120.
- Arms, explanation SFT only, 3,600 train rows, 2 epochs, seeds 0-4. M = `rm-mix` (grant, trial, mortgage, SNAP). R4 = Medicaid and WIC (both new real domains, 120 rule families each arm and 900 rows per domain) plus M's exact mortgage and SNAP rows (`train.py export --reuse`). R4 - M swaps 2 invented domains for 2 real ones and nothing else.
- Held-out tests, never trained by either arm, equal weight: IRS dependent (original and new families pooled) and FMLA leave. Domain files written before any model answers them. Secondary: mortgage-x and SNAP-x, own minus wrong-reason with Gemini.
- Primary endpoint: `joint`, uncertified explanations count as failures. Score per seed = mean of the 2 held-out domains' rates.
- Test: R4 - M on per-seed scores, Welch t 95% CI over the 5 + 5 seeds (seeds are the unit, since seed spread exceeds family noise), family-clustered CI beside it. R4 better if the CI excludes 0, equivalent if it lies within ±3 points, otherwise inconclusive. Guardrail: the accuracy CI must exclude a 5-point loss for the winner.
- Result (primary, eval `arms-readout`): R4 better. Joint success R4 - M +6.9 points [+5.1, +8.6] over the 2 domains. IRS dependents +8.1, [+3.4, +12.8] over seeds and [+6.0, +10.2] over families (R4 22.5% vs M 14.4%), FMLA +5.6, [+3.1, +8.1] and [+4.1, +7.2] (13.4% vs 7.8%). Accuracy passes the guardrail and favors R4 (+6.6 [+3.0, +10.2]), explanation correctness +7.6 [+5.5, +9.8].
- Secondary (eval `arms-secondary`): own minus wrong-reason does not differ, R4 - M -0.4 [-1.9, +1.2] over mortgage-x and SNAP-x (-1.9 [-4.6, +0.9] and +1.1 [-0.3, +2.6]). Joint success on those shared domains splits: M better on mortgage (-1.7 [-3.4, -0.1]), R4 better on SNAP (+2.6 [+1.0, +4.3]), mean +0.5 [-0.9, +1.8]. The clear R4 edge is on real rules neither arm trained on.
- Caveats: M seeds 0-2 and their IRS dependent answers came from the grid, which had already shown real-only ahead of mixed on IRS correctness, so FMLA is the clean confirmation. Medicaid and WIC share household and income tests with IRS dependents, so topic closeness may carry part of that win. R4 also has 16% more training tokens (5.52M vs 4.76M) and real names and statutory phrasing that pretraining knows, so "real" bundles those. A token-matched arm with anonymized names would separate them.

### Adding invented domains to real ones (registered Nov 29, before any R4+I run)
- Question: added on top of a fixed real set, does cheap invented rule data help held-out real rules? Every test above swaps rows at a fixed total.
- Arms: R4 (the 5 seeds above) vs R4+I = R4's exact 3,600 rows plus M's exact 1,800 grant and trial rows, 5,400 rows, 2 epochs, so 1.5x the steps, seeds 0-4. Tests, endpoint and guardrail as in the arms test. Helps if the CI excludes 0 upward, hurts if downward, equivalent within ±3 points, otherwise inconclusive.
- Steps control (added Nov 29, 23:40, before any R4+I result was read): R4e3 = R4's 3,600 rows for 3 epochs, seeds 0-2, so R4+I - R4e3 separates the added rows from the added steps.
- Result (primary, eval `r4i-readout`): inconclusive, with no sign of help. Joint success R4+I - R4 -1.2 points [-4.5, +2.1] (16.8% vs 17.9%). IRS dependents -1.3, [-7.2, +4.7] over seeds and [-2.3, -0.2] over families, FMLA -1.1, [-4.0, +1.9] and [-2.0, -0.1]. The seed CI crosses the -3 margin, so this is not equivalence. Accuracy passes the guardrail (-0.8 [-3.2, +1.6]), explanation correctness -1.5 [-4.7, +1.8].
- Steps control (eval `r4e3-readout`): R4e3 also reaches 16.8%, R4+I - R4e3 -0.1 [-3.9, +3.8] (3 seeds). R4e3 repeats R4's real rows a 3rd time, so it is not a pure steps match.
- Secondary, mortgage-x and SNAP-x, which both arms train (eval `r4i-secondary`): R4+I - R4 joint +1.7 [+0.4, +2.9] (mortgage +2.2 [+0.5, +3.8], SNAP +1.1 [-0.3, +2.6]), own minus wrong-reason +1.6 [-0.2, +3.3]. Against R4e3 the joint difference is -0.5 [-5.8, +4.8] (eval `r4e3-secondary`). Held-out simulator, R4+I - R4: own minus wrong-reason -1.2 [-3.3, +0.8] (eval `r4i-heldout-sim`).
- Read: no detectable help from invented rows on top of a fixed real set. The seed CI rules out a gain above 2.1 points on held-out real rules but allows a loss up to 4.5. Their small edge on trained real domains may be extra steps.
- Round 2 (grant, trial and mortgage, 5,853 rows) vs mortgage-only (its 2,040 mortgage rows, a subset), seen before registering: mortgage joint success +6.0 [3.4, 8.8] (eval `mortgage-gemini`), on a trained domain. Seeds 1-2 of mortgage-only were added as a robustness run.

## Post hoc reads

- Round 2 and mortgage-only (evals `v1-gemini`, `mortgage-gemini`). Paired Gemini gain, v1 / mortgage: round 2 +0.104 / +0.074 [0.015, 0.131], mortgage-only +0.014 / +0.055 [-0.017, 0.127]. Accuracy, v1: round 2 +0.033 [0.020, 0.049], mortgage-only +0.029 [0.007, 0.051]. Training on mortgage moves the mortgage gain from +0.008 (round 1) to +0.074.
  - Round 2 - mortgage-only on mortgage: joint success +6.6 points [+4.4, +8.7] (Holm p 0.003), gain +0.020 [-0.027, +0.065], accuracy -2.9 [-5.6, -0.3] (Holm p 0.084). Round 2 has 2.9x the rows and steps, so this does not isolate the invented rows.
- Wrong-reason control on the grid, own minus wrong, Gemini (inv / real / mix): v1 +7.0 / +7.6 / +5.9, mortgage +1.5 / +3.7 / +3.3, SNAP +13.5 / +7.1 / +4.7, IRS dependent +3.5 / +0.5 / +2.4. Opus: v1 +9.7 / +10.1 / +11.4, mortgage +3.4 / +13.4 / +13.6, SNAP +11.0 / +5.6 / +6.0.
- Arithmetic: case text states every computed value, so no model computes. Among denials where the failing rule reads a derived value, real and mixed models gain most (mortgage real +9.2 vs +0.6 and mixed +20.2 vs +0.6, SNAP mixed +17.1 vs -0.7), invented-trained models don't.
- New test families (registered Nov 14, a robustness check, not a retest): families of review and IRS dependent that no grid model trained on, and new families of the 4 training domains (`data/*-x.jsonl`). Pooled only where old minus new covers 0, which holds everywhere except Opus SNAP invented-only (+5.6 [1.6, 10.0]).
  - Holm-clear pooled gain contrasts, Gemini: mix - inv +5.8 [2.6, 9.1] and real - inv +5.4 on mortgage. On v1 invented-only leads (mix - inv -2.5, real - inv -3.4). None on SNAP, review or IRS dependent.
  - Opus on the new mortgage and SNAP families (registered Nov 20 before any result, `sim.sh` with `SIMS=own+shuf`): mix - real on mortgage replicates after the prompt fix at half the size, -3.3 [-6.4, -0.3] new alone (Holm 0.064), -3.4 [-6.0, -0.8] pooled (Holm 0.008), accuracy equal (-1.2 [-2.8, 0.3]). SNAP -2.9 [-5.0, -0.7] new alone, -1.8 [-3.9, 0.4] pooled. Mixed beats invented-only on mortgage (+4.5 [1.5, 7.4] pooled).
- Mix vs real-only after the prompt fix (readouts fixed before the rerun, Corrections). Primary endpoint order was set after the Nov 20 Opus result, so it is a post hoc choice. Mix - real, pooled, Gemini / Opus (evals `{mortgage-split,snap}-x-pool-grid-{gemini,opus}[-raw]`):
  - Own minus wrong (primary): mortgage +0.7 [-1.2, 2.6] / +0.8 [-1.0, 2.7], SNAP -1.0 [-2.6, 0.7] / -1.0 [-2.8, 0.8].
  - Raw own minus shuffled: mortgage -0.1 [-2.2, 2.1] / -1.2 [-3.1, 0.8], SNAP -1.4 [-3.1, 0.1] / -0.0 [-1.5, 1.5].
  - Paired gain (registered): mortgage +0.5 [-2.0, 3.2] / -3.4 [-6.0, -0.8], SNAP -1.0 [-3.6, 1.7] / -1.8 [-3.9, 0.4].
  - No primary contrast clears 0 under either simulator. The Opus paired mortgage gap splits by arithmetic into -1.2 from the explanation runs and -2.2 from the decision-only runs (their own gain, mix 6.5 vs real 4.3). SNAP own minus wrong, mix - inv, pooled, is -8.5 [-11.6, -5.4] under Gemini and +1.2 [-1.7, 4.1] under Opus.
  - Over all 6 tests, own minus wrong averages inv / real / mix 6.6 / 5.7 / 4.6 under Gemini and 6.9 / 8.6 / 9.7 under Opus (eval `grid-seeds`). For mix - real no test clears Holm under either. Opus mortgage mix - real on the 24 original families flips by seed (+3.1, -9.0, -5.6).
- Held-out reads added for the report (written Nov 29, 21:28, before any of these results was read). Post hoc, descriptive, no new training, from a review of the paper draft. Reads: Gemini own, shuffled and wrong-reason passes on the existing R4 and M answers (seeds 0-4) on IRS dependents and FMLA, untrained Qwen3.5-9B on the same tests (thinking off, the trained runs' prompt and decoding), and an extract-then-engine ceiling (`extract.py`: Gemini 3.5 Flash-Lite returns the case's facts as JSON, the rule engine decides and writes the 4 lines, on the cases M seed 0 answered). The ceiling favors the extraction step, since the engine holds the formalized rules and `gen.py` kept only prose this same Gemini model re-extracts.
  - Held-out simulator (evals `dependent-pool-arms`, `fmla-arms`, `arms-heldout-sim`), IRS / FMLA, means over 5 seeds. Own explanation accuracy: M 73.8 / 69.6, R4 73.8 / 66.4. Always-"unchanged": M 86.9 / 76.6, R4 73.5 / 69.5 (R4 - M -10.3 [-15.2, -5.4]). Own minus wrong-reason: M +5.2 / +7.5, R4 +6.5 / +7.8, R4 - M +0.8 [-1.8, +3.5]. Own minus shuffled: M -3.5 / -1.8, R4 +1.4 / +1.8, R4 - M +4.2 [+1.2, +7.3]. Read: the cited reason informs the simulator in both arms with no arm difference, real training makes answers respond to edits more, and neither arm clearly beats "unchanged".
  - Extract-then-engine (evals `dependent-pool-xe`, `fmla-xe`): joint success 87.7% [82.7, 91.4] IRS and 85.2% [80.8, 88.7] FMLA, base-case accuracy 100% on both, "cannot determine" right on 71% and 48% (the extractor fills in removed facts). 3 of 2,795 rows errored on an out-of-range extracted value and count as wrong.
  - Untrained Qwen3.5-9B (evals `dependent-pool-base`, `fmla-base`): joint success 2.4% [1.4, 3.7] IRS and 1.0% [0.4, 1.7] FMLA, accuracy 57.8% and 54.9%. It almost always denies (approve cases right 0.2% and 8.8%, deny 99.6% and 97.9%, "cannot determine" 0%).
  - Mentor splits (written Nov 30 after the results above, `arms.py --detail`, eval `arms-detail`), M / R4, IRS then FMLA, means over 5 seeds. Decisive edit, new answer matches the engine: 53.7 / 62.2, 60.9 / 71.8. Both answers right: 17.9 / 33.7, 30.8 / 47.8. New answer right given the original was right: 27.5 / 47.0, 45.0 / 64.3. Irrelevant edit, answer unchanged: 96.6 / 92.8, 90.6 / 92.7.
    Own minus wrong-reason when the original decision was right: +1.7 / +3.1, +7.0 / +8.4, wrong: +8.8 / +12.1, +8.2 / +6.3. Valid explanations on wrong decisions: 2 to 5%. "Cannot determine" on the cases that need it: 14.4 / 29.5, 22.3 / 31.8. The removed fact matters more than its role: R4 59% when citizenship is missing and 11% for the share of support, and 21 to 36% for each role.
- Error analysis, IRS dependent (`errors.py`, 25 wrong decisions and 25 simulator misses from the 9 explanation-trained grid runs, labels in `data/errors-dependent.jsonl`, eval `dependent-errors`). Wrong decisions cite a rule that an exception waives (690 of 2,309) or that covers the other claim type (757). Simulator misses: the edit fixes the cited reason and the answer stays deny (326 of 549 answer-stays misses). The model says "cannot determine" on 76 of 684 cases that need it, so training taught the format, not the scope and exceptions of the IRS rules.

## Claim probes (E1, E2, E4, registered Nov 21 by Eitan, before any result)

- E4, engine-scored faithfulness (`faith.py`, no new passes). Per edit-bank item it reads the model's explanation of the base case, its answer on the edited case and the Gemini prediction. `engine_faithful`: the decision `engine.implied_decision` reaches from the explanation's cited facts and assumptions with the edit applied equals the answer. Split by `cited` (the edit touches a cited fact) and `uncited`. Also `changed[cited|uncited]` (answer differs from the base answer, no engine) and `abstain` on remove edits. CIs resample template families, seeds pooled. Descriptive, no contrast family. Code smoke-tested on `base-thinkoff` before this entry, no grid run scored.
  - Result (Nov 22, `outputs/faith/<file>.json`, explanation runs, simulator passes from before the prompt fix). `engine_faithful[cited]` inv / real / mix: v1 .88 / .76 / .87, mortgage .74 / .95 / .91, SNAP .58 / .86 / .84, review (new families) .66 / .64 / .68, IRS dependent .28 / .43 / .50. Faithfulness follows the kind trained on, like correctness. On the held-out tests there is no clear order (IRS dependent mix [.42, .57] vs real-only [.33, .51]).
  - IRS dependent is the failure case for every mix. When an edit changes a cited fact the answer moves only 17 / 37 / 48% of the time, and when the removed fact decides the case the model says cannot determine 1 / 7 / 21% of the time (v1 75 / 70 / 84%). The models do not act on their own stated reasons there.
  - Caveat: the engine fills uncited facts with their true values, so `engine_faithful` also rewards answering correctly. `changed[cited]` against `changed[uncited]` needs no engine.
- E1, prior-conflict probe (`probe.py`, `data/{mortgage-split,snap,dependent}-pc.jsonl`). Real-domain test cases decided by one threshold moved off its value (mortgage `min_score` up 60 or down 20, SNAP `resource_limit` $3,000 to $4,500 or $1,500, IRS dependent `qc_age` under 19 to under 23 or under 17), alternating up and down by case.
  - Design change (Nov 22, before any answer on a probe file): moving the threshold on the unchanged cases gave too few conflicts (mortgage / SNAP / IRS 33 / 0 / 2), so each test-slice prose case is edited to the moved rule and its other deciding rules repaired. Each gives a `-pc` record (moved rule) and a `-pcc` control (original rule), 115 / 86 / 138 cases. Edit banks hold only pivotal_replace and noncrossing_replace, so gain on probe files is not comparable in level. All 18 grid models answer the 3 files, no training.
  - Primary read: `prior_follow` (answer equals the decision under the original rule) on `-pc`, per mix, pooled over the 3 files, the 3 pairwise mix contrasts Holm-adjusted, with control accuracy on `-pcc`. Prediction: real-only follows the original threshold most, invented-only least, mixed between. If real-only is not above invented-only, the claim fails.
  - Result (tallied Nov 30 from the committed `-pc` runs, explanation-trained, 3 seeds, no CI): accuracy on the moved rule vs on the original rule. SNAP: real 83.7 vs 85.7, mixed 89.9 vs 83.3, trial + SNAP 86.8 vs 82.6, invented 61.6 vs 56.6, grant + mortgage 58.1 vs 56.6. Mortgage: real 97.1 vs 93.3, grant + mortgage 98.0 vs 95.1. IRS dependents: 51-60 on both for every mix. A model that trained on the domain applies a moved limit as well as the original one. The Holm-adjusted `prior_follow` contrast in `analysis/e1_prior.py` is not rerun here.
- E2, mixed-2 arm. 2 new mixes at the specialists' dose: `rm-gm` (grant + mortgage) and `rm-ts` (trial + SNAP), 3,600 rows at 1,800 per domain, epoch 2, 3 seeds x 2 conditions, 12 runs. Same test files plus the 3 probe files. Primary read: correctness and the simulator readouts in the Corrections order, each test and the 6-test mean, Holm over all 10 pairs of the 5 mixes per test (`score.sh` `grid2`).
  - Decision rule: gm and ts both above real-only and invented-only on held-out tests means mixing kinds matters at equal domain count. Tied with real-only means real rules alone are enough. Mix above gm and ts means its edge was domain variety. Grid power (5-8 points) cannot read a null, so a tie is reported as no detected difference.
  - Result for the poster's Fig. 8 (evals `{mortgage-split,snap,dependent}-faith` on the gm and ts explanation-trained runs, 3 seeds, `engine_faithful[cited]`, 100 bootstrap draws): mortgage gm 0.944 [0.923, 0.966], ts 0.717 [0.650, 0.765]. SNAP gm 0.454 [0.337, 0.567], ts 0.848 [0.810, 0.884]. IRS dependents gm 0.216 [0.139, 0.284], ts 0.444 [0.371, 0.515]. Each mix is faithful on the real domain it trained on and not on the other, and neither is on IRS.

## Corrections

- Simulator edit-ID leak (found Nov 21, fix registered before any rerun result). The simulator saw the bank id as Edit ID, which ends in the edit kind (`pivotal_replace`, `noncrossing_replace`). On v1 a rule from that suffix and the original decision predicts 95.5% of explanation-SFT answers, about what Opus got with no explanation. Shuffle partners also had another decision in 483 of 748 v1 seed-0 items, so their Policy support contradicted the Decision line kept.
  - Fix: an opaque Edit ID and a same-decision partner whenever the policy has one. Every simulator pass the cited evals read reran (`resim.py`), Opus got wrong-reason passes on the 9 grid explanation runs, scoring reads the opaque id. Round 1 Opus passes, the Opus no-explanation passes and the 2-simulator error check ran before the fix and are not cited.
  - Readouts fixed before the rerun: registered endpoints keep their definitions. Mixed vs real-only reads own minus wrong-reason on the explanation runs first (`--contrast-raw account`), then raw own minus shuffled, then the registered paired gain. The simulators disagree only if the primary contrasts clear 0 in opposite directions on mortgage or SNAP (pooled).
  - Before the fix (evals `*-grid-{gemini,opus}-raw`): the Opus mortgage gap was -6.5, -2.8 from the explanation runs and -3.7 from the subtraction.
- 19% flip-rate: on Nov 30 `errors.py` was found to count an edit as an engine flip when the engine's new answer differed from the model's old answer. Against the engine's own original answer, the model's decision changes on 263 of 1,386 flipping edits (19%, was 286 of 1,226, 23%). Eval `dependent-errors`, the other tallies are unchanged.
- Scoring of real-domain enum names (Nov 24): an exact display name maps to its value before the negation guard, and the value "none" counts as a value. Gold targets went from 0.22-0.80 valid to 0.91-1.0 on the real domains. Every report eval rescored: SNAP correctness +25-26 points for real-only and mixed (real-only 32.0% to 58.2%), mean correctness over 6 tests 39.0 / 35.8 / 44.5 to 39.8 / 40.2 / 49.4 (inv / real / mix), gain and accuracy unchanged.

## Limits

- 1 schema, 1 model size (9B). 3 invented training domains and 4 real ones, 2 held-out domains per kind. "Unseen family" reuses training rule shapes.
- Gain transfer to real rules is not shown. Round 1 mortgage gain is near 0 and the registered IRS test is negative. The arms test shows real training domains help held-out real-rule accuracy and correctness, and paired gain there is unmeasured (own minus wrong-reason ties across arms). Invented rows added on top of real ones show no gain there.
- CIs pool the 3 seeds and resample families only. Holm covers the 3 contrasts within 1 test, metric and simulator, not 6 tests x 2 simulators. Grid power (5-8 points) cannot read a null. Opus is not temperature-controlled, so a rerun can differ slightly.
- Real-only dose arm not run (rm-real at 1,800 rows). After the prompt fix mixed and real-only tie on mortgage on the primary contrast, so it has no gap left to explain.
- Real bundles topic closeness, 16% more tokens and names pretraining knows. No token-matched arm with anonymized names.

## Sources

- Closest work: CREDIT 2610.35295 (model's own reliance as the target), Doi et al. 2512.07288 (attribution-derived explanation supervision), Mayne et al. 2509.09396 and 2602.02639 and Hase and Potts 2602.20710 (simulatability), Karvonen et al. 2608.16747 (no-uplift baseline), Guo et al. 2606.32038 (explanations track the drifted model). Morishita et al. 2411.12498 (a synthetic logic corpus helps logic, math and coding benchmarks, the counterpoint). No paper found that compares invented and real rule domains as fine-tuning data at matched rows, rule families and steps on held-out real rule domains.
- Also: Breaking the Chain 2603.16475 (accuracy up, faithfulness flat). Mixing and priors: Chandra et al. 2512.22255, Yamin et al. 2506.15732, Xu et al. 2601.18352. Benchmarks: RuleArena 2412.08972, AbstentionBench 2506.09038, ConditionalQA 2110.06884, policy compliance 2603.00369. Self-prediction: Binder et al. 2410.13787, Chua et al. 2403.05518.
