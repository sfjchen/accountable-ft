"""
gain_paper.py
Draws the gain forest plot at the paper's column width, so its text prints at about 8 pt. Run from this folder.
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INV, REAL, INK, GREY = "#2A78D6", "#EB6834", "#222222", "#6B6B6B"
plt.rcParams.update({"font.family": ["Helvetica", "Arial"], "font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GREY, "xtick.color": GREY, "ytick.color": INK,
                     "pdf.fonttype": 42})
with open("data/gain.csv") as f:
    rs = list(csv.DictReader(f))
fig, ax = plt.subplots(figsize=(3.03, 1.8), layout="constrained")
for i, r in enumerate(rs):
    g, lo, hi = float(r["gain"]), float(r["lo"]), float(r["hi"])
    c, m = (INV, "o") if r["kind"] == "invented" else (REAL, "s")
    ax.errorbar(g, i, xerr=[[g - lo], [hi - g]], fmt=m, color=c, ms=4.5, capsize=2.5, lw=1.2)
    ax.text(g, i - 0.2, f"{g:+.1f}".replace("-", "−"), ha="center", va="bottom", fontsize=7.5)
ax.axvline(0, color=INK, lw=0.7, zorder=0)
ax.set_yticks(range(len(rs)), [r["test"].replace("rule sets", "families") for r in rs])
ax.set_ylim(len(rs) - 0.5, -0.8)
ax.set_xlim(-14, 16)
ax.grid(axis="x", color="#DDDDDD", lw=0.5)
ax.set_axisbelow(True)
ax.set_xlabel("paired gain (%, 95% CI)", color=GREY)
fig.savefig("out/mpl_gain_paper.pdf")
