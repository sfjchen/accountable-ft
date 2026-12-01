"""
build_poster.py
Builds the poster as an editable 30 x 20 inch slide (poster.pptx) for upload to Google Slides. Every text block is
its own text box, Fig. 1 and 2 are native tables and Fig. 3 is drawn from native shapes and arrows, so each piece
can be dragged and edited in Slides. The 5 data figures (Fig. 4-8) are images from img/, Fig. 5 from matplotlib, and Fig. 9 is a native table.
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
X0, COLW, GAP, TOP, BOT = 0.7, 9.1, 0.65, 3.9, 19.5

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


def arrow(x1, y1, x2, y2, both=False, head=True, dash=False):
    """
    Draws a straight grey arrow between 2 points, with a 2nd head when both is set, no head when head is unset and
    a dashed line when dash is set.
    """
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = rgb(INK2), Pt(1.5)
    ln = c.line._get_or_add_ln()
    if dash:
        ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    if head:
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
    text(x + 4.9, y + 1.62, 3.4, 0.3, ["A real model answer on a new mortgage case. The simulator reads lines 1–3 only."], 10, INK2,
         gap=0)
    node(0, 1.95, 1.95, 1.2, PEACH, ["**Engine edits 1 fact**", "and knows the right new answer"])
    node(2.4, 2.02, 2.05, 1.05, BLUE, ["**Same model**", "answers the edited case"])
    node(5.6, 1.95, 3.5, 1.2, GREY, ["**Frozen simulator** sees the policy, lines 1–3 and the edit, [i]never the case[/i],"
                                    " and predicts the new answer"])
    arrow(x + 1.95, y + 0.78, x + 2.4, y + 0.78)
    arrow(x + 4.45, y + 0.78, x + 4.9, y + 0.78)
    arrow(x + 0.97, y + 1.3, x + 0.97, y + 1.95)
    arrow(x + 1.95, y + 2.55, x + 2.4, y + 2.55)
    arrow(x + 8.5, y + 1.6, x + 8.5, y + 1.95)
    arrow(x + 4.45, y + 2.55, x + 5.6, y + 2.55, both=True)
    text(x + 4.45, y + 2.22, 1.15, 0.3, ["match?"], 12, INK2, align=PP_ALIGN.CENTER)
    arrow(x + 0.97, y + 3.15, x + 0.97, y + 3.24, head=False, dash=True)
    arrow(x + 0.97, y + 3.24, x + 7.35, y + 3.24, head=False, dash=True)
    arrow(x + 7.35, y + 3.24, x + 7.35, y + 3.15, dash=True)
    text(x + 1.5, y + 3.25, 5.3, 0.2, ["the simulator also gets the edit and the policy"], 10, INK2,
         align=PP_ALIGN.CENTER, gap=0)
    return 3.45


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
        if kind == "setup":
            return sum(lines(t, SMALL, COLW) for t in p) * lh(SMALL) + 0.1
        if kind == "img":
            im = Image.open(f"img/{p[0]}.png")
            return COLW * p[1] * im.height / im.width + 0.1
        if kind == "tab":
            return p[2] * len(p[1]) + 0.08
        if kind == "score":
            return 3.52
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
        elif kind == "setup":
            text(x, y, COLW, h, p, SMALL, gap=0)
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


# Title band and summary strip.
s = box(X0, 0.5, 28.6, 1.6, BAND)
text(0, 0, 0, 0, ["Enhancing Model Accountability via Fine-Tuning: Does It Carry Over to Real Rules?"], 48, "FFFFFF",
     align=PP_ALIGN.CENTER, shape=s, anchor=MSO_ANCHOR.TOP, bold=True, pad=0.12, gap=0)
text(X0, 1.5, 28.6, 0.5, ["**Jonathan Chen, Eitan Green**      Mentor: Cyrus Zhou      CS 224V, Fall 2026, Stanford University"],
     28, "FFFFFF", align=PP_ALIGN.CENTER)
box(X0, 2.22, 28.6, 1.55, GREY)
cards = [("1. Invented rules", "Training the model to explain its answers makes those explanations predict what it"
          " does: **+9.9 points**. This also holds on an invented domain it never saw."),
         ("2. Real rules the model never saw", "The model gets more answers right (58% to 71%), but its explanations"
          " stop predicting what it does."),
         ("3. Real or invented training data", "Training on 4 real domains instead of 2 invented + 2 real gives"
          " **6.9 points** more right answers with correct explanations. The best model still gets only 13–23%.")]
for k, (h, t) in enumerate(cards):
    text(X0 + 0.1 + k * (COLW + GAP), 2.3, COLW - 0.1, 1.4, ["**" + h + "**", t], 20)
column(0, [
    ("head", "Problem"),
    ("bul", ["Models now screen loans and benefits. A reviewer needs the real reason behind each decision.",
             "**Question:** does training on invented, real or mixed rules make a model's explanations hold up on"
             " real rules it has not seen?"]),
    ("head", "Background"),
    ("tab", ([2, 4.4, 2.7], [["", "Trained on", "Never trained on"],
                             ["[b]Invented[/b] by us", "grant, clinical trial, review", "permit"],
                             ["[o]Real[/o] U.S. programs", "mortgage, SNAP (food aid), Medicaid, WIC (nutrition aid)",
                              "IRS dependents, FMLA (job leave)"]], 0.62)),
    ("cap", "**Fig. 1.** 10 eligibility domains with the same rule format. Invented = rules we made up. Test rules are"
            " always new to the model."),
    ("bul", ["A **rule engine** gives each case's right answer and how changing a fact should change it. Invented"
             " rules can't be memorized from pretraining.",
             "**Accuracy:** is the decision right? **Faithfulness:** does the answer change when, and only when, the"
             " model's own explanation says it should?",
             "**Prior work** (Zhou et al. 2026, Hase and Potts 2026) trained models on explanations. To our"
             " knowledge, none compared invented with real training rules at matched size."]),
    ("head", "Methods"),
    ("tab", ([2.9, 1.9, 2.0, 2.3], [["", "Input", "Line 1", "Lines 2–4"],
                                    ["", "policy + case", "decision", "explanation"],
                                    ["**Explanation training**", "shown", "[b]trained on[/b]", "[b]trained on[/b]"],
                                    ["**Decision-only control**", "shown", "[b]trained on[/b]", "shown, no loss"]],
             0.42)),
    ("cap", "**Fig. 2.** 2 ways to fine-tune Qwen3.5-9B on the same cases. Blue = trained on."),
    ("score", None),
    ("cap", "**Fig. 3.** How we score, no LLM judge. Gemini sees the explanation and a change to the case, never the"
            " case, and predicts our model's new answer. **Simulatability gain** (Chen et al. 2023) = how much better"
            " it predicts with our model's own explanation than with another case's."),
])
column(1, [
    ("head", "Experiment 1. Invented rules"),
    ("setup", ["**Trained on:** grant, clinical trial, review (all invented).",
               "**Tested on:** new rules in those domains, and permit."]),
    ("img", ("sim_invented", 0.95)),
    ("cap", "**Fig. 4.** New rules in the invented domains. Gap between the top 2 bars = simulatability gain. Minus"
            " 1.6 for the model trained without explanations: **+9.9** [6.6, 13.1]."),
    ("bul", ["[b]+9.9[/b] [6.6, 12.9] on permit, an invented domain never trained on.",
             "Replacing the cited facts with true facts that don't matter cuts the gain by [b]7.9 points[/b]. The"
             " explanation has to give the right reason.",
             "77% of explanations correct vs 0% without explanation training, at the same accuracy."]),
    ("head", "Experiment 2. Real rules the model never saw"),
    ("setup", ["**Trained on:** 3 mixes of 3,600 cases: invented (grant + trial), real (mortgage + SNAP), all 4.",
               "**Tested on:** IRS dependents."]),
    ("img", ("gain_mpl", 0.82)),
    ("cap", "**Fig. 5.** Top 3 rows: Experiment 1 model. IRS rows: the 3 mixes, a test we planned in advance that"
            " failed."),
    ("img", ("sim_real", 0.78)),
    ("cap", "**Fig. 6.** Fig. 4 on IRS dependents. The model's own explanation does no better than another case's,"
            " and guessing “no change” does best."),
    ("bul", ["Accuracy still improves: 58% untrained to 71%. Over all tests the all 4 mix is most accurate"
             " ([b]87%[/b] vs 80% and 78%)."]),
])
column(2, [
    ("head", "Experiment 3. Real or invented training data"),
    ("setup", ["**Trained on:** 2 invented + 2 real vs 4 real (Medicaid, WIC, mortgage, SNAP), 5 runs each.",
               "**Tested on:** IRS dependents, FMLA leave."]),
    ("img", ("ladder", 0.88)),
    ("cap", "**Fig. 7.** Right answer with a correct explanation (%). Dots = 5 runs. A solver (Gemini reads the"
            " facts, our rule engine decides) reaches 87.7 and 85.2, so the cases can be solved."),
    ("bul", ["4 real beat 2 invented + 2 real by [o]+6.9 points[/o] [5.1, 8.6], in a test planned in advance. The"
             " real set has 16% more text.",
             "Adding the invented cases back on top: no gain, −1.2 [−4.5, 2.1]. On mortgage only they helped, +6.6"
             " [4.4, 8.7]."]),
    ("head", "Analysis. Learned one domain at a time"),
    ("img", ("faith", 0.58)),
    ("cap", "**Fig. 8.** Answer follows the explanation after a cited fact changes. Dark = trained on it."),
    ("tab", ([3.1, 1.35, 1.35, 1.6, 1.6], [["% of changes", "IRS 2 + 2", "IRS 4 real", "FMLA 2 + 2", "FMLA 4 real"],
                                         ["Irrelevant: answer stays", "97", "93", "91", "93"],
                                         ["Should flip: model flips", "28", "[o]47[/o]", "45", "[o]64[/o]"]], 0.44)),
    ("cap", "**Fig. 9.** Domains neither model trained on, 5 runs. 2 + 2 = 2 invented + 2 real."),
    ("bul", ["Models keep their answer when they should but rarely flip it when they should. Real training helps by"
             " about 20 points.",
             "The model reads the rule it is given: change a real limit (SNAP assets, $3,000 to $4,500) and it uses"
             " the new one about as well."]),
    ("head", "Conclusions"),
    ("bul", ["Invented rules teach a model faithful explanations.",
             "On new real rules, accuracy carries over but faithfulness does not.",
             "To carry over, train on real rules similar to the target."]),
])
prs.save("../poster.pptx")
