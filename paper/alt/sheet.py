"""
sheet.py
Lays the 3 versions of each data figure side by side (current TikZ, matplotlib, ggplot2) in out/compare.png, 1 row
per figure, so the versions can be compared at the same width. Run from this folder after the 2 figure scripts.
"""
from PIL import Image, ImageDraw, ImageFont

W, PAD, HDR = 1100, 30, 60
figs = [("sim_invented", "Fig. 4"), ("sim_real", "Fig. 6"), ("gain", "Fig. 5"), ("ladder", "Fig. 7"), ("why", "Fig. 8")]
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
grid = []
for name, _ in figs:
    row = []
    for pre in ("tk", "mpl", "gg"):
        im = Image.open(f"out/{pre}_{name}.png").convert("RGB")
        row.append(im.resize((W, round(im.height * W / im.width)), Image.LANCZOS))
    grid.append(row)
H = HDR + sum(max(im.height for im in row) + PAD for row in grid)
sheet = Image.new("RGB", (PAD + 3 * (W + PAD) + 130, H), "white")
d = ImageDraw.Draw(sheet)
for j, t in enumerate(("A. current (TikZ)", "B. matplotlib", "C. ggplot2")):
    d.text((130 + PAD + j * (W + PAD), 12), t, fill="black", font=font)
y = HDR
for (name, lab), row in zip(figs, grid):
    d.text((14, y + 10), lab, fill="black", font=font)
    for j, im in enumerate(row):
        sheet.paste(im, (130 + PAD + j * (W + PAD), y))
    y += max(im.height for im in row) + PAD
    d.line([(0, y - PAD // 2), (sheet.width, y - PAD // 2)], fill="#CCCCCC", width=2)
sheet.save("out/compare.png")
print(sheet.size)
