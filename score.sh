#!/bin/bash
# Rescores every eval the report cites, each under stamp-run (~/dev/scripts/stamp-run on PATH, else a plain log),
# from a clean checkout of the commit to stamp. Every eval is independent, so a Slurm array can run them at once.
#   bash score.sh list        prints the evals, 1 per line: <log label> <command>
#   bash score.sh run <i>     runs eval i (1-based) under stamp-run, log final-<label>-eval-<commit>-<date>.log
#   bash score.sh all         runs every eval in turn
# Env: LOGS (stamp-run logs, default ~/dev/logs, JSON tables in LOGS/evals-final), PY (default python3),
#   RAW=<cond> (run only: adds --contrast-raw <cond>, label and JSON get a -raw suffix).
# The extended test families are scored only once their simulator passes exist (the last run's shuf file).
set -euo pipefail
LOGS=${LOGS:-$HOME/dev/logs} PY=${PY:-python3} J=${LOGS:-$HOME/dev/logs}/evals-final
E="$PY evaluate.py"

# Prints the run files of conditions $2... with prefix $1 (runs/ or runs/sim-opus/), seeds 0-2 at epoch 2.
r() {
  local d=$1 c s
  shift
  for c in "$@"; do for s in 0 1 2; do printf '%s ' "$d$c-e2-s$s.jsonl"; done; done
}

# Prints the 18 grid run files on test prefix $1, each joined with the same run on prefix $2 (pooled) when given.
g() {
  local m c s
  for m in inv real mix; do for c in account decision; do for s in 0 1 2; do
    printf '%s ' "runs/$1rm-$m-$c-e2-s$s.jsonl${2:++runs/$2rm-$m-$c-e2-s$s.jsonl}"
  done; done; done
}

# The same with the mixed-2 arm (gm, ts) added: 30 run files on test prefix $1.
g2() {
  local m c s
  for m in inv real mix gm ts; do for c in account decision; do for s in 0 1 2; do
    printf '%s ' "runs/$1rm-$m-$c-e2-s$s.jsonl"
  done; done; done
}

# Prints every eval as "<label> <command>".
evals() {
  local f p d sd o op fo B R
  # Opus simulates only the grid (resim.py), so the main, permit and prompted-control evals are Gemini only
  for sd in gemini:runs/; do
    d=${sd#*:}
    echo "v1-${sd%:*} $E $(r $d account decision) ${d}base-thinkoff.jsonl $(r $d r2-account r2-decision)" \
      "$(r $d mo-account mo-decision)--data data/v1.jsonl --bank data/v1.bank.jsonl" \
      "--compare decision --contrast '' r2 mo --json $J/v1-${sd%:*}.json"
    p=mortgage-split-
    echo "mortgage-${sd%:*} $E $(r $d ${p}account ${p}decision) ${d}${p}base-thinkoff.jsonl" \
      "$(r $d ${p}r2-account ${p}r2-decision) $(r $d ${p}mo-account ${p}mo-decision)" \
      "--data data/mortgage-split.jsonl --bank data/mortgage-split.bank.jsonl --compare decision" \
      "--contrast mortgage-split mortgage-split-r2 mortgage-split-mo --json $J/mortgage-${sd%:*}.json"
  done
  for sd in gemini:runs/; do
    d=${sd#*:} o=${sd%:*}
    echo "permit-$o $E $(r $d permit-account permit-decision) ${d}permit-base-thinkoff.jsonl" \
      "--data data/permit.jsonl --bank data/permit.bank.jsonl --compare decision --json $J/permit-$o.json"
    for f in v1 mortgage-split; do
      p=; [ $f = v1 ] || p=$f-
      echo "$f-peA-$o $E $(r $d ${p}account ${p}decision ${p}pe-decision) --data data/$f.jsonl" \
        "--bank data/$f.bank.jsonl --compare pe-decision --json $J/$f-peA-$o.json"
      echo "$f-peB-$o $E $(r $d ${p}account ${p}pe-account) --data data/$f.jsonl --bank data/$f.bank.jsonl" \
        "--compare pe-account --json $J/$f-peB-$o.json"
    done
  done
  for f in v1 mortgage-split snap dependent; do
    p=; [ $f = v1 ] || p=$f-
    for sd in gemini:runs/ opus:runs/sim-opus/; do
      R=$(g "$p" | sed "s#runs/#${sd#*:}#g")
      echo "$f-grid-${sd%:*} $E $R--data data/$f.jsonl --bank data/$f.bank.jsonl --compare decision" \
        "--contrast ${p}rm-mix ${p}rm-real ${p}rm-inv --json $J/$f-grid-${sd%:*}.json"
    done
  done
  # epoch 1 on v1: exploratory, since epoch 2 is the fixed one
  echo "v1-e1-gemini $E runs/account-e1-s0.jsonl runs/account-e1-s1.jsonl runs/account-e1-s2.jsonl" \
    "runs/decision-e1-s0.jsonl runs/decision-e1-s1.jsonl runs/decision-e1-s2.jsonl --data data/v1.jsonl" \
    "--bank data/v1.bank.jsonl --compare decision --json $J/v1-e1-gemini.json"
  # round 1 without the 67 flagged test items and their edits: a sensitivity check
  echo "v1-noflag-gemini $E $(r runs/ account decision)--data data/v1.jsonl --bank data/v1.bank.jsonl" \
    "--drop data/v1.flagged.txt --compare decision --json $J/v1-noflag-gemini.json"
  # extended test families: the new families alone, then pooled with the original ones (a+b runs and 2 banks, so
  # evaluate also prints the old-minus-new gain per mix)
  for fo in review-x:v1 dependent-x:dependent v1-x:v1 snap-x:snap mortgage-split-x:mortgage-split; do
    f=${fo%:*} o=${fo#*:} op=
    [ $o = v1 ] || op=$o-
    # Opus scores only the files it simulated (the new mortgage and SNAP families, own, shuffled and wrong passes)
    for sd in gemini:runs/ opus:runs/sim-opus/; do
      d=${sd#*:}
      [ -s $d$f-rm-mix-decision-e2-s2.simulate_shuf.jsonl ] || continue
      B=; [ -s $d$f-base-thinkoff.simulate_shuf.jsonl ] && B="$d$f-base-thinkoff.jsonl "
      echo "$f-grid-${sd%:*} $E $(g $f- | sed "s#runs/#$d#g")$B--data data/$f.jsonl --bank data/$f.bank.jsonl" \
        "--compare decision --contrast $f-rm-mix $f-rm-real $f-rm-inv --json $J/$f-grid-${sd%:*}.json"
      echo "$f-pool-grid-${sd%:*} $E $(g "$op" $f- | sed "s#runs/#$d#g")--data data/$o.jsonl data/$f.jsonl" \
        "--bank data/$o.bank.jsonl data/$f.bank.jsonl --compare decision --contrast ${op}rm-mix ${op}rm-real" \
        "${op}rm-inv --json $J/$f-pool-grid-${sd%:*}.json"
    done
  done
  # real vs invented arms (R4 - M) and invented added to real (R4+I - R4): each arm pair's explanation runs, seeds
  # 0-4, on the 2 held-out domains (IRS dependents with the original and new families pooled, FMLA) with the
  # family-clustered contrast, the readout over both JSONs, the secondary domains (mortgage-x and SNAP-x, Gemini own
  # and wrong-reason passes) and every simulator score on the held-out ones (and R4+I - R4e3, the exploratory steps
  # control: R4 for 3 epochs, seeds 0-2)
  for t in arms:r4:mix r4i:r4i:r4 r4e3:r4i:r4e3; do
    IFS=: read -r t m1 m2 <<< "$t"
    # <mix>e<k> runs train k epochs (seeds 0-2), the others 2 (seeds 0-4)
    A=$(for m in $m1 $m2; do e=2 n=4; [[ $m =~ e([0-9]+)$ ]] && e=${BASH_REMATCH[1]} n=2
      for s in $(seq 0 $n); do printf 'rm-%s-account-e%s-s%s ' $m $e $s; done; done)
    C="--contrast-raw account --contrast"
    echo "dependent-pool-$t $E $(for x in $A; do printf 'runs/dependent-%s.jsonl+runs/dependent-x-%s.jsonl ' $x $x
      done)--data data/dependent.jsonl data/dependent-x.jsonl --bank data/dependent.bank.jsonl" \
      "data/dependent-x.bank.jsonl $C dependent-rm-$m1 dependent-rm-$m2 --json $J/dependent-pool-$t.json"
    for f in fmla mortgage-split-x snap-x; do
      echo "$f-$t $E $(for x in $A; do printf 'runs/%s-%s.jsonl ' $f $x; done)--data data/$f.jsonl" \
        "--bank data/$f.bank.jsonl $C $f-rm-$m1 $f-rm-$m2 --json $J/$f-$t.json"
    done
    P="$PY arms.py --arms rm-$m1 rm-$m2$([ $t = r4e3 ] && echo ' --seeds 3' || true)"
    echo "$t-readout $P $J/dependent-pool-$t.json $J/fmla-$t.json"
    echo "$t-secondary $P $J/mortgage-split-x-$t.json $J/snap-x-$t.json --secondary"
    # every simulator score on the held-out domains
    echo "$t-heldout-sim $P $J/dependent-pool-$t.json $J/fmla-$t.json --heldout"
    # each arm's mean and sd over seeds: engine-scored edit pairs, scores by decision right or wrong, and
    # "cannot determine" by the removed fact
    echo "$t-detail $P $J/dependent-pool-$t.json $J/fmla-$t.json --detail"
  done
  # error analysis on IRS dependents: the dump of every scored case and edit, then the tally of leading causes
  R=$(for m in inv real mix; do for s in 0 1 2; do printf 'dependent-rm-%s-account-e2-s%s ' $m $s; done; done)
  echo "dependent-errors bash -c \"$E $(for x in $R; do printf 'runs/%s.jsonl ' $x; done)--data data/dependent.jsonl" \
    "--bank data/dependent.bank.jsonl --json $J/errors-dump.json --dump $J/errors > /dev/null &&" \
    "$PY errors.py --dump $J/errors --runs $R--data data/dependent.jsonl --tally\""
  # mixed-2 arm: its own contrast family on the 4 original test files, once its runs exist
  for f in v1 mortgage-split snap dependent; do
    p=; [ $f = v1 ] || p=$f-
    [ -s runs/${p}rm-ts-decision-e2-s2.simulate_shuf.jsonl ] || continue
    for sd in gemini:runs/ opus:runs/sim-opus/; do
      [ -s ${sd#*:}${p}rm-ts-decision-e2-s2.simulate_shuf.jsonl ] || continue
      echo "$f-grid2-${sd%:*} $E $(g2 "$p" | sed "s#runs/#${sd#*:}#g")--data data/$f.jsonl --bank" \
        "data/$f.bank.jsonl --compare decision --contrast ${p}rm-gm ${p}rm-ts ${p}rm-real ${p}rm-inv ${p}rm-mix" \
        "--json $J/$f-grid2-${sd%:*}.json"
    done
  done
  # prior-conflict probe: every grid model on the moved-threshold real files, evaluate.py
  # (accuracy, validity and gain split by prior_conflict) and faith.py (prior_follow, engine faithfulness)
  for f in mortgage-split-pc snap-pc dependent-pc; do
    [ -s runs/$f-rm-mix-decision-e2-s2.simulate_shuf.jsonl ] || continue
    R=$(g2 $f- | tr ' ' '\n' | while read -r x; do if [ -s "$x" ]; then printf '%s ' "$x"; fi; done)
    echo "$f-grid-gemini $E $R--data data/$f.jsonl --bank data/$f.bank.jsonl --compare decision --contrast" \
      "$f-rm-mix $f-rm-real $f-rm-inv --json $J/$f-grid-gemini.json"
    echo "$f-faith $PY faith.py $R--data data/$f.jsonl --bank data/$f.bank.jsonl --json $J/$f-faith.json"
  done
  # registered prior-conflict read: prior_follow per mix on the moved-threshold files, Holm over inv/real/mix
  echo "e1-prior $PY analysis/e1_prior.py"
  # engine-scored faithfulness on every grid model, original and held-out test files
  for f in v1 mortgage-split snap dependent review-x; do
    p=; [ $f = v1 ] || p=$f-
    d=$f
    R=$(g2 "$p" | tr ' ' '\n' | while read -r x; do if [ -s "$x" ]; then printf '%s ' "$x"; fi; done)
    echo "$f-faith $PY faith.py $R--data data/$d.jsonl --bank data/$d.bank.jsonl --json $J/$f-faith.json"
  done
  # the extract-then-engine baseline (extract.py) on the arms' held-out cases
  echo "dependent-pool-xe $E runs/dependent-extract-engine-s0.jsonl+runs/dependent-x-extract-engine-s0.jsonl" \
    "--data data/dependent.jsonl data/dependent-x.jsonl --bank data/dependent.bank.jsonl" \
    "data/dependent-x.bank.jsonl --json $J/dependent-pool-xe.json"
  echo "fmla-xe $E runs/fmla-extract-engine-s0.jsonl --data data/fmla.jsonl --bank data/fmla.bank.jsonl" \
    "--json $J/fmla-xe.json"
  # the untrained model on the same 2 held-out domains (cluster.sh base, thinking off)
  echo "dependent-pool-base $E runs/dependent-base-thinkoff.jsonl+runs/dependent-x-base-thinkoff.jsonl" \
    "--data data/dependent.jsonl data/dependent-x.jsonl --bank data/dependent.bank.jsonl" \
    "data/dependent-x.bank.jsonl --json $J/dependent-pool-base.json"
  echo "fmla-base $E runs/fmla-base-thinkoff.jsonl --data data/fmla.jsonl --bank data/fmla.bank.jsonl" \
    "--json $J/fmla-base.json"
  # Claude Opus 5.5 zero-shot on the same held-out cases (infer.py on Anthropic's OpenAI-compatible endpoint)
  echo "dependent-pool-opus $E runs/dependent-opus-zs.jsonl+runs/dependent-x-opus-zs.jsonl" \
    "--data data/dependent.jsonl data/dependent-x.jsonl --json $J/dependent-pool-opus.json"
  echo "fmla-opus $E runs/fmla-opus-zs.jsonl --data data/fmla.jsonl --json $J/fmla-opus.json"
  # Opus with 3 solved R4 training cases in the prompt vs zero-shot, paired on a stratified sample of base cases
  echo "dependent-pool-opus-3shot $E runs/dependent-opus-3shot-c25.jsonl+runs/dependent-x-opus-3shot-c25.jsonl" \
    "runs/dependent-opus-zs-c25.jsonl+runs/dependent-x-opus-zs-c25.jsonl --data data/dependent.jsonl" \
    "data/dependent-x.jsonl --compare dependent-opus-zs-c25 --json $J/dependent-pool-opus-3shot.json"
  echo "fmla-opus-3shot $E runs/fmla-opus-3shot-c40.jsonl runs/fmla-opus-zs-c40.jsonl --data data/fmla.jsonl" \
    "--compare fmla-opus-zs-c40 --json $J/fmla-opus-3shot.json"
  # joint success with the IRS claim type and the FMLA leave reason wording relaxed (lenient.py)
  for d in dependent:dep fmla:fmla; do
    f=${d%%:*} k=${d##*:} g=
    for a in base:base-thinkoff M:rm-mix-account-e2 R4:rm-r4-account-e2 Opus:opus-zs; do
      x=${a##*:} r=
      for s in $( [ "${x#rm-}" != "$x" ] && echo -s0 -s1 -s2 -s3 -s4 || echo "-"); do
        s=${s#-}; s=${s:+-$s}
        r+="${r:+,}runs/$f-$x$s.jsonl"; [ $f = dependent ] && r+="+runs/dependent-x-$x$s.jsonl"
      done
      g+=" ${a%%:*}=$r"
    done
    echo "$f-lenient $PY lenient.py $k$g"
  done
  # the grid gains seed by seed, from the grid JSON tables above
  echo "grid-seeds $PY seeds.py $J"
}

mkdir -p "$J"
case ${1:?usage: bash score.sh list | run <i> | all} in
  list) evals | nl -w2 -s' ' ;;
  run)
    ln=$(evals | sed -n "${2:?missing eval number}p")
    [ -n "$ln" ] || { echo "no eval $2"; exit 1; }
    [ -z "${RAW:-}" ] || ln=$(sed -E "s/^([^ ]+)/\1-raw/; s/\.json( |\$)/-raw.json --contrast-raw $RAW\1/" <<< "$ln")
    # without stamp-run (Jon's ~/dev/scripts), the output goes to LOGS/final-<label>-eval.log with no header
    if command -v stamp-run > /dev/null; then
      eval "STAMP_DIR=$LOGS stamp-run final-${ln%% *}-eval -- ${ln#* }" > /dev/null
    else
      eval "${ln#* }" > "$LOGS/final-${ln%% *}-eval.log" 2>&1
    fi ;;
  all) n=$(evals | wc -l); for i in $(seq "$n"); do bash "$0" run "$i"; done ;;
esac
