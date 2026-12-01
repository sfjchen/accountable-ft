"""
build_poster.py
Builds the poster as an editable 30 x 20 inch slide (poster.pptx) for upload to Google Slides. Every text block is
its own text box, Fig. 1 and 2 are native tables and Fig. 3 is drawn from native shapes and arrows, so each piece
can be dragged and edited in Slides. The 5 data figures (Fig. 4-8) are images from img/.
Mirrors the text of ../poster.tex. Run from this folder: python3 build_poster.py
"""
import math
import re
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from PIL import Image

BAND, INV, REAL, INK, INK2 = "8C1515", "2A78D6", "EB6834", "222222", "5F5F5F"
GREY, PEACH, BLUE, TERM, TERMBAR = "F1F0EC", "FBEDE6", "E8F0FA", "1E1E1E", "3A3A3C"
FONT, MONO = "Arial", "Roboto Mono"
BODY, SMALL, HEAD = 20, 16, 28
X0, COLW, GAP, TOP, BOT = 0.7, 9.1, 0.65, 3.62, 18.3

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(30), Inches(20)
sl = prs.slides.add_slide(prs.slide_layouts[6])


def rgb(h):
    """
    Converts a hex string to an RGBColor.
    """
    return RGBColor.from_string(h)


def runs(par, text, size, color=INK, font=FONT, bold=False):
    """
    Adds text to a paragraph as runs. **x** is bold, [b]x[/b] bold blue, [o]x[/o] bold orange, [i]x[/i] italic,
    [m]x[/m] monospace.
    """
    for tok in re.split(r"(\*\*.+?\*\*|\[[boim]\].+?\[/[boim]\])", text):
        if not tok:
            continue
        r = par.add_run()
        f = r.font
        f.size, f.name, f.bold, f.color.rgb = Pt(size), font, bold, rgb(color)
        if tok.startswith("**"):
            tok, f.bold = tok[2:-2], True
        elif tok[0] == "[" and tok[2] == "]" and tok.endswith("]"):
            k, tok = tok[1], tok[3:-4]
            if k in "bo":
                f.bold, f.color.rgb = True, rgb(INV if k == "b" else REAL)
            elif k == "i":
                f.italic = True
            else:
                f.name = MONO
        r.text = tok


def plain(text):
    """
    Strips the run markup from a string, for length estimates.
    """
    return re.sub(r"\*\*|\[/?[boim]\]", "", text)


def lines(text, size, w):
    """
    Estimates how many lines a paragraph takes at a font size in a box w inches wide.
    """
    return max(1, math.ceil(len(plain(text)) / (w * 72 / (size * 0.46))))


def box(x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
    """
    Adds a shape with an optional fill and outline and no shadow, and returns it.
    """
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb, s.line.width = rgb(line), Pt(1)
    else:
        s.line.fill.background()
    return s


def text(x, y, w, h, paras, size, color=INK, align=PP_ALIGN.LEFT, bullet=False, shape=None, anchor=MSO_ANCHOR.TOP,
         font=FONT, bold=False, pad=0.0, gap=3):
    """
    Writes paragraphs into a new text box, or into a given shape, with optional bullets.
    """
    s = shape or sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = s.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(pad)
    for i, t in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.space_after = align, Pt(gap)
        if bullet:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.3))), pPr.set("indent", str(-Inches(0.3)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            pPr.append(bu)
        runs(p, t, size, color, font, bold)
    return s


def arrow(x1, y1, x2, y2, both=False):
    """
    Draws a straight grey arrow between 2 points, with a 2nd head when both is set.
    """
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = rgb(INK2), Pt(1.5)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
    if both:
        ln.append(ln.makeelement(qn("a:headEnd"), {"type": "triangle"}))


def table(x, y, w, widths, rows, rowh=0.42):
    """
    Adds a native table with a grey header row. Cell text takes the run markup. Returns its height in inches.
    """
    h = rowh * len(rows)
    g = sl.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(w), Inches(h))
    tb = g.table
    tb.first_row = tb.horz_banding = False
    tot = sum(widths)
    for j, cw in enumerate(widths):
        tb.columns[j].width = Inches(w * cw / tot)
    for i, row in enumerate(rows):
        tb.rows[i].height = Inches(rowh)
        for j, t in enumerate(row):
            c = tb.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = rgb(GREY if i == 0 else "FFFFFF")
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            runs(c.text_frame.paragraphs[0], t, SMALL, bold=(i == 0))
    return h


def score(x, y):
    """
    Draws Fig. 3, the scoring loop, from native shapes: the model's answer as a Terminal window, the engine edit,
    the model's 2nd answer and the frozen simulator. Returns its height in inches.
    """
    def node(nx, ny, w, h, fill, t):
        s = box(x + nx, y + ny, w, h, fill, "C9C7C0")
        text(0, 0, 0, 0, t, 13.5, align=PP_ALIGN.CENTER, shape=s, anchor=MSO_ANCHOR.MIDDLE, pad=0.06, gap=0)

    node(0, 0.25, 1.95, 1.05, GREY, ["**Case + policy**", "1 applicant's facts, the program's rules"])
    node(2.4, 0.25, 2.05, 1.05, BLUE, ["**Qwen3.5-9B, LoRA**", "writes a decision and an explanation"])
    box(x + 4.9, y, 4.2, 1.6, TERM, shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.05
    bar = box(x + 4.9, y, 4.2, 0.3, TERMBAR, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    bar.adjustments[0] = 0.25
    for i, c in enumerate(("FF5F57", "FEBC2E", "28C840")):
        box(x + 5.02 + i * 0.2, y + 0.085, 0.13, 0.13, c, shape=MSO_SHAPE.OVAL)
    text(x + 5.0, y + 0.38, 4.05, 1.2, ["Decision: deny", "Policy support: gift funds from a relative =",
                                        "  $40,000 (R6); signed gift letter = no (R6)", "Assumptions: none",
                                        "Smallest change: signed gift letter -> yes"], 10.5, "F2F2F2", font=MONO, gap=1)
    text(x + 4.9, y + 1.62, 3.4, 0.3, ["A real model answer. The simulator reads lines 1-3."], 10, INK2, gap=0)
    node(0, 1.95, 1.95, 1.2, PEACH, ["**Engine edits 1 fact**", "and knows the right new answer"])
    node(2.4, 2.02, 2.05, 1.05, BLUE, ["**Same model**", "answers the edited case"])
    node(5.6, 1.95, 3.5, 1.2, GREY, ["**Frozen simulator** sees the policy, lines 1-3 and the edit, [i]never the case[/i],"
                                    " and predicts the new answer"])
    arrow(x + 1.95, y + 0.78, x + 2.4, y + 0.78)
    arrow(x + 4.45, y + 0.78, x + 4.9, y + 0.78)
    arrow(x + 0.97, y + 1.3, x + 0.97, y + 1.95)
    arrow(x + 1.95, y + 2.55, x + 2.4, y + 2.55)
    arrow(x + 8.5, y + 1.6, x + 8.5, y + 1.95)
    arrow(x + 4.45, y + 2.55, x + 5.6, y + 2.55, both=True)
    text(x + 4.45, y + 2.22, 1.15, 0.3, ["match?"], 12, INK2, align=PP_ALIGN.CENTER)
    return 3.2


def column(k, blocks):
    """
    Lays out 1 column top to bottom. Blocks are (kind, payload) pairs. Spare height is shared out above the section
    heads after the 1st, so the 3 columns end on the same line.
    """
    x = X0 + k * (COLW + GAP)
    lh = lambda size: size * 1.2 / 72

    def height(kind, p):
        if kind == "head":
            return 0.58
        if kind == "bul":
            return sum(lines(t, BODY, COLW - 0.3) * lh(BODY) + 0.05 for t in p) + 0.08
        if kind == "cap":
            return lines(p, SMALL, COLW) * lh(SMALL) + 0.12
        if kind == "img":
            im = Image.open(f"img/{p[0]}.png")
            return COLW * p[1] * im.height / im.width + 0.1
        if kind == "tab":
            return p[2] * len(p[1]) + 0.08
        if kind == "score":
            return 3.3
        if kind == "ex":
            return sum(lines(t, SMALL, COLW - 0.2) * lh(SMALL) + 0.04 for t in p) + 0.25

    tot = sum(height(*b) for b in blocks)
    nh = sum(1 for b in blocks if b[0] == "head") - 1
    extra = (BOT - TOP - tot) / max(nh, 1)
    if extra < 0:
        print(f"column {k + 1} overflows by {-extra * nh:.2f} in")
    y, first = TOP, True
    for kind, p in blocks:
        h = height(kind, p)
        if kind == "head":
            y += 0 if first else max(extra, 0)
            first = False
            s = box(x, y, COLW, 0.5, BAND)
            text(0, 0, 0, 0, [p], HEAD, "FFFFFF", shape=s, anchor=MSO_ANCHOR.MIDDLE, bold=True, pad=0.1, gap=0)
        elif kind == "bul":
            text(x, y, COLW, h, p, BODY, bullet=True)
        elif kind == "cap":
            text(x, y, COLW, h, [p], SMALL, INK2)
        elif kind == "img":
            w = COLW * p[1]
            sl.shapes.add_picture(f"img/{p[0]}.png", Inches(x + (COLW - w) / 2), Inches(y), Inches(w))
        elif kind == "tab":
            table(x, y, COLW, p[0], p[1], p[2])
        elif kind == "score":
            score(x, y)
        elif kind == "ex":
            s = box(x, y, COLW, h - 0.1, PEACH)
            text(0, 0, 0, 0, p, SMALL, shape=s, pad=0.1)
        y += h


# Title band, summary strip and footer.
s = box(X0, 0.5, 28.6, 1.6, BAND)
text(0, 0, 0, 0, ["Can Fine-Tuning Make a Model's Stated Reasons Predict What It Does?"], 56, "FFFFFF",
     align=PP_ALIGN.CENTER, shape=s, anchor=MSO_ANCHOR.TOP, bold=True, pad=0.12, gap=0)
text(X0, 1.5, 28.6, 0.5, ["**Jonathan Chen, Eitan Green**      Mentor: Cyrus Zhou      CS 224V, Fall 2026, Stanford University"],
     28, "FFFFFF", align=PP_ALIGN.CENTER)
box(X0, 2.22, 28.6, 1.25, GREY)
cards = [("1. Invented rules", "Explanation training makes the model's next answer **9.9 points** easier to"
          " predict, so its stated reason tells a reviewer more."),
         ("2. Real rules", "On real rules the model never trained on, the gain disappears. Results on invented rules do"
          " not certify a deployed system."),
         ("3. Real or invented training data", "Training on real rules adds **6.9 points** of"
          " right, correctly explained answers, to only 13-23%. Keep a solver or a check.")]
for k, (h, t) in enumerate(cards):
    text(X0 + 0.1 + k * (COLW + GAP), 2.3, COLW - 0.1, 1.1, ["**" + h + "**", t], 20.5)
box(X0, 18.45, 28.6, 1.05, GREY)
foot = ["**References.** [1] Chen et al. 2023, Do Models Explain Themselves? [2] Mayne et al. 2026, A Positive Case for"
        " Faithfulness. [3] Zhou et al. 2026, CREDIT. [4] Hase and Potts 2026, Counterfactual Simulation Training.",
        "**Contributions.** Jonathan: rule engine, case generator, fine-tuning runs. Eitan: evaluation, edit set,"
        " baselines, mortgage domain. Both: error analysis and writing.",
        "**Sources and thanks.** Real rules follow U.S. program rules for 2026 or 2027, simplified. Sources per domain"
        " are in our repository. We thank our mentor Cyrus Zhou."]
for k, t in enumerate(foot):
    text(X0 + 0.1 + k * (COLW + GAP), 18.53, COLW - 0.1, 0.9, [t], 15.5)

column(0, [
    ("head", "Problem"),
    ("bul", ["Agents screen loans and benefits. Audits need their real reasons.",
             "**Question:** with no solver in the loop, can fine-tuning make a model's stated reasons predict what it"
             " does when the facts change?"]),
    ("head", "Background"),
    ("tab", ([2, 4.4, 2.7], [["", "Trained on", "Never trained on"],
                             ["[b]Invented[/b] by us", "grant, clinical trial, review", "permit"],
                             ["[o]Real[/o] U.S. programs", "mortgage, SNAP (food aid), Medicaid, WIC (nutrition aid)",
                              "IRS dependents, FMLA (job leave)"]], 0.62)),
    ("cap", "**Fig. 1.** 10 eligibility domains, 1 rule format. In trained domains we also keep whole rule sets out of"
            " training, so every test policy is new to the model."),
    ("bul", ["**Prior work** [3, 4] trained models on explanations. To our knowledge, none compared invented with real"
             " training rules at matched size.",
             "A **rule engine** gives each case's exact decision, the fewest facts that force it, and edits with known"
             " outcomes.",
             "The model writes a decision and an **explanation**, its stated reasons. [i]Valid[/i] = the engine"
             " certifies the cited facts as sufficient and minimal."]),
    ("head", "Methods"),
    ("tab", ([2.9, 1.9, 2.0, 2.3], [["", "Input", "Line 1", "Lines 2-4"],
                                    ["", "policy + case", "decision", "explanation"],
                                    ["**Explanation training**", "shown", "[b]trained on[/b]", "[b]trained on[/b]"],
                                    ["**Decision-only control**", "shown", "[b]trained on[/b]", "shown, no loss"]],
             0.42)),
    ("cap", "**Fig. 2.** 2 ways to fine-tune Qwen3.5-9B (LoRA) on the same rows and the same tokens."),
    ("score", None),
    ("cap", "**Fig. 3.** Scoring, no LLM judge. The simulator is a 2nd model (Gemini)."),
    ("bul", ["**Simulatability gain** [1, 2] = the simulator's accuracy with the model's own explanation minus with"
             " another case's."]),
])
column(1, [
    ("head", "Experiment 1. Invented rules"),
    ("img", ("sim_invented", 0.95)),
    ("cap", "**Fig. 4.** New rule sets in the invented training domains. The gap between the top 2 bars is the"
            " simulatability gain. The control's gap is 1.6, so explanation training adds **+9.9** [6.6, 13.1]."),
    ("bul", ["The same [b]+9.9[/b] [6.6, 12.9] on permit, a domain never trained on.",
             "The gain depends on the cited reason. Citing true but non-deciding facts costs [b]7.9 points[/b].",
             "Valid explanations 77% vs 0%, accuracy equal (97.6% vs 97.2%)."]),
    ("head", "Experiment 2. Real rules never trained on"),
    ("img", ("gain", 0.8)),
    ("cap", "**Fig. 5.** Simulatability gain added by explanation training, in points of simulator accuracy, 95% CI."
            " Blue = invented-rule tests, orange = real-rule tests. IRS rows: 3 training sets in the test we planned"
            " before the runs, which failed."),
    ("img", ("sim_real", 0.95)),
    ("cap", "**Fig. 6.** Same bars as Fig. 4, on IRS dependents, never trained on (invented + real training). The"
            " model's own explanation does not beat another case's, and the baseline beats the simulator."),
    ("bul", ["With Claude Opus as the simulator, IRS gains are also about 0."]),
])
column(2, [
    ("head", "Experiment 3. Real or invented training data"),
    ("img", ("ladder", 0.94)),
    ("cap", "**Fig. 7.** Joint success (%) = right decision and valid explanation, on real rules no model trained on."
            " Dots = 5 training runs. Solver = Gemini reads the facts, our rule engine decides."),
    ("bul", ["4 real domains beat 2 + 2 by [o]+6.9 points[/o] [5.1, 8.6], in a test planned before the runs. Caveat:"
             " 16% more tokens, familiar names.",
             "Adding invented rows: no gain on unseen real rules, -1.2 [-4.5, 2.1]. On mortgage with little real data:"
             " +6.6 [4.4, 8.7] at 2.9x the steps."]),
    ("head", "Conclusions"),
    ("bul", ["Stated reasons became predictive only on rules the model knew.",
             "It did not carry over to real rules, where the model misses exceptions:"]),
    ("img", ("why", 0.88)),
    ("cap", "**Fig. 8.** IRS dependents, 9 runs. With so few flips, always-unchanged wins in Fig. 6."),
    ("ex", ["**Example, IRS rule R2.** Must be a U.S. citizen or resident, [i]unless[/i] a U.S. citizen taxpayer legally"
            " adopted the person and they lived together all year.",
            "**Model:** deny, citing [m]citizen or resident=no (R2)[/m]. Correct.",
            "**Edit:** adopted -> yes, lived together 12 months. **Engine and simulator:** approve.",
            "**Model on the edited case:** deny, same reason."]),
    ("bul", ["An explanation can predict the model and be wrong. On wrong decisions it adds +6 to +12 points and is"
             " valid 2-5% of the time.",
             "To deploy: test and train on the real rules, and keep a solver or a check.",
             "**Limits:** 1 base model, simplified U.S. rules, 2 unseen real domains.",
             "**Next:** a length-matched real training set with program names removed."]),
])
prs.save("../poster.pptx")
