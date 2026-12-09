"""
Compares the size of the invented and real domains: facts and default rules per domain file, and mean words of rule
text per distinct policy in the swap test's training sets and the 2 held-out real tests.
Usage: python analysis/domain_shape.py
"""
import collections, gzip, json, os, re, statistics, yaml


def read(p):
    """
    Returns the records of a jsonl file, reading p.gz when p is missing.
    """
    with open(p) if os.path.exists(p) else gzip.open(p + ".gz", "rt") as f:
        return [json.loads(l) for l in f]


pols = collections.defaultdict(set)
for p in ("data/rm-mix.sft.train.jsonl", "data/rm-r4.sft.train.jsonl", "data/dependent.jsonl", "data/fmla.jsonl"):
    for r in read(p):
        txt = r["policy_text"] if "policy_text" in r else r["messages"][1]["content"]
        pols[re.match("[a-z]+", r["id"])[0]].add("\n".join(re.findall(r"^R\d+\. .*", txt, re.M)))
print("domain | facts | defaults | policies | mean words of rules")
for d in ("grant", "trial", "medicaid", "wic", "mortgage", "snap", "dependent", "fmla"):
    with open(f"domains/{d}.yaml") as f:
        y = yaml.safe_load(f)
    print(d, len(y["facts"]), len(y["defaults"]), len(pols[d]),
        round(statistics.mean(len(p.split()) for p in pols[d])), sep=" | ")
