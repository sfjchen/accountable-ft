# 1-minute video script

Jonathan Chen and Eitan Green, CS 224V fall 2026. About 169 spoken words, 60 seconds at a brisk pace. The wording follows the poster's summary cards. Every number is from the paper
(`main.tex`) and poster (`poster.tex`), which name the logs.

| Time | On screen | Voice |
|---|---|---|
| 0:00-0:08 | Poster title, then the Problem section | AI agents now screen loans and benefits, and an audit needs their real reasons. Can fine-tuning make a model's explanations hold up on real rules it has not seen? |
| 0:08-0:20 | Methods, Fig. 3, pointing at the Terminal window and then the simulator box | We fine-tune Qwen 9B to give a decision and an explanation, checked by a rule engine. A frozen simulator never sees the case. From the explanation and an edit, it predicts the new answer. |
| 0:20-0:30 | Experiment 1, Fig. 4 | On invented rules it works. Training the model to explain makes its next answer 9.9 points easier to predict than a matched control, at equal accuracy. |
| 0:30-0:42 | Experiment 2, Fig. 5 and 6, then Fig. 8 in Conclusions | On real rules it never saw, accuracy still rises, from 58 to 71 percent, but the gain disappears. The model changes its answer on only 19 percent of the edits that should flip it. |
| 0:42-0:52 | Experiment 3, Fig. 7 | Training on real rules instead of half invented gives 6.9 points more right, correctly explained answers. That is still only 13 to 23 percent, against 85 to 88 with a solver. |
| 0:52-1:00 | Conclusions section | So test and train on the real rules, and keep a solver or a check. |

## Recording notes

- Record the 2 of us presenting the poster, or screen-record `poster.pdf` zoomed to each section. No terminal shot.
- 1 speaker per half keeps the cuts simple: Jonathan 0:00-0:30, Eitan 0:30-1:00.
- The link goes in the staff sheet "CS224V Final Project Presentations", our row.

## Demo video (optional, not part of the 1-minute video)

`demo.mp4` (64 seconds, also `demo.gif`) records `python demo.py --step`, the replay of 1 committed IRS dependents case
with no model call. `vhs paper/demo.tape` from the repo root re-records it. It has no sound. Narration to read over it:

| Time | On screen | Voice |
|---|---|---|
| 0:00-0:07 | Title and what the replay does | This replays 1 real case from our runs. Nothing is generated live. |
| 0:07-0:15 | [1] Policy, 8 IRS rules | The policy is IRS dependent rules. Rule 2 needs citizenship, unless the taxpayer adopted the person and they lived together all year. |
| 0:15-0:22 | [2] Case file | The model reads this case file. The simulator never sees it. |
| 0:22-0:29 | [3] Model answer | The fine-tuned model denies and cites rule 2: not a citizen or resident. |
| 0:29-0:35 | [4] Rule engine check | Our engine checks it with no LLM judge. The decision is right, the explanation is not valid. |
| 0:35-0:42 | [5] Edit | The engine edits the case so the exception applies. The right answer is now approve. |
| 0:42-0:48 | [6] Simulator | A simulator that saw only the answer and the edit predicts approve. |
| 0:48-0:54 | [7] Model on the edited case | The model still denies, with the same reason. |
| 0:54-1:04 | [8] Result | The reason did not predict the model, and the model missed the exception. This is the failure we measure on real rules. |

