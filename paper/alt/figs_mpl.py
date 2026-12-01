"""
figs_mpl.py
Draws matplotlib candidates for the poster's 4 data figures (simulator accuracy bars, the gain forest plot, joint
success by training set, and the error breakdown) from the CSV files in data/, the same numbers figs.tex uses.
Writes PNG and SVG files to out/ with the prefix mpl_. Run from this folder: python3 figs_mpl.py
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INV, REAL, INK, GREY = "#2A78D6", "#EB6834", "#222222", "#6B6B6B"
plt.rcParams.update({"font.family": ["Helvetica", "Arial"], "font.size": 13, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": GREY, "xtick.color": GREY, "ytick.color": INK,
                     "svg.fonttype": "none"})


def rows(name):
    """
    Reads data/<name>.csv into a list of dicts.
    """
    with open(f"data/{name}.csv") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    """
    Saves a figure as out/mpl_<name>.png and .svg.
    """
    for ext in ("png", "svg", "pdf"):
        fig.savefig(f"out/mpl_{name}.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def sim(panel, col):
    """
    Draws the 3 simulator accuracy bars of 1 panel with the always-unchanged baseline as a dashed line.
    """
    rs = [r for r in rows("sim") if r["panel"] == panel]
    fig, ax = plt.subplots(figsize=(8, 2.6))
    for i, (r, a) in enumerate(zip(rs, (1.0, 0.55, 0.28))):
        v = float(r["acc"])
        ax.barh(i, v, height=0.62, color=col, alpha=a)
        ax.text(v + 0.012, i, f"{v:.2f}", va="center", fontweight="bold", color=INK)
    b = float(rs[0]["baseline"])
    ax.axvline(b, color=INK, ls="--", lw=1.2)
    ax.text(b, -0.62, f"always-unchanged baseline {b:.2f}", ha="center", va="bottom", fontsize=11)
    ax.set_yticks(range(3), [r["row"] for r in rs])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("simulator accuracy on the model's post-edit answer", color=GREY)
    ax.text(1.02, 0.5, f"gap\n{rs[0]['gap']}", transform=ax.get_yaxis_transform(), va="center", fontweight="bold")
    save(fig, f"sim_{panel}")


def gain():
    """
    Draws the simulatability gain of each test with its 95% CI as a forest plot.
    """
    rs = rows("gain")
    fig, ax = plt.subplots(figsize=(5.3, 2.5))
    for i, r in enumerate(rs):
        g, lo, hi = float(r["gain"]), float(r["lo"]), float(r["hi"])
        c, m = (INV, "o") if r["kind"] == "invented" else (REAL, "s")
        ax.errorbar(g, i, xerr=[[g - lo], [hi - g]], fmt=m, color=c, ms=8, capsize=4, lw=1.8)
        ax.text(g, i - 0.28, f"{g:+.1f}".replace("-", "−"), ha="center", va="bottom", fontsize=10.5)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(range(len(rs)), [r["test"] for r in rs])
    ax.invert_yaxis()
    ax.set_xlim(-14, 16)
    ax.grid(axis="x", color="#DDDDDD", lw=0.7)
    ax.set_axisbelow(True)
    ax.set_xlabel("simulatability gain from explanation training (points, 95% CI)", color=GREY, fontsize=11)
    save(fig, "gain")


def ladder():
    """
    Draws joint success by training set on the 2 held-out real domains, with 1 dot per training run.
    """
    rs, sd = rows("ladder"), rows("seeds")
    cols = {"base": "#C9C9C9", "mixed": INV, "real": REAL, "solver": GREY}
    doms = ["IRS dependents", "FMLA leave"]
    fig, axs = plt.subplots(1, 2, figsize=(9, 2.9), sharey=True)
    for ax, d in zip(axs, doms):
        rd = [r for r in rs if r["domain"] == d]
        for i, r in enumerate(rd):
            v = float(r["joint"])
            ax.barh(i, v, height=0.62, color=cols[r["kind"]])
            pts = [float(s["joint"]) for s in sd if s["domain"] == d and s["row"] == r["row"]]
            ax.plot(pts, [i] * len(pts), "o", ms=4, color=INK, mec="white", mew=0.5)
            ax.text(max([v] + pts) + 2, i, f"{v:.1f}", va="center", fontweight="bold")
        ax.set_title(d, fontsize=13, fontweight="bold")
        ax.set_xlim(0, 100)
        ax.set_xlabel("joint success (%)", color=GREY)
        ax.set_yticks(range(len(rd)), [r["row"] for r in rd])
    axs[0].invert_yaxis()
    save(fig, "ladder")


def why():
    """
    Draws the 2 error breakdowns as stacked full-width bars.
    """
    rs = rows("why")
    bars = list(dict.fromkeys(r["bar"] for r in rs))
    fig, axs = plt.subplots(2, 1, figsize=(9, 3.4))
    for ax, b in zip(axs, bars):
        left = 0
        for r, c in zip([r for r in rs if r["bar"] == b], (REAL, "#F4A888", "#ECEAE4")):
            v = float(r["share"])
            ax.barh(0, v, left=left, color=c, edgecolor="white", lw=2)
            ax.text(left + v / 2, 0, f"{v:.0f}%", ha="center", va="center", fontweight="bold",
                    color="white" if c == REAL else INK)
            ax.text(left + v / 2, -0.62, r["part"], ha="center", va="top", fontsize=11)
            left += v
        ax.set_title(b, loc="left", fontsize=13, fontweight="bold")
        ax.set_xlim(0, 100)
        ax.set_ylim(-1.3, 0.45)
        ax.axis("off")
    fig.subplots_adjust(hspace=0.5)
    save(fig, "why")


sim("invented", INV)
sim("real", REAL)
gain()
ladder()
why()
