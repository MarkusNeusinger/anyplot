""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-24
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 fills the affected symbols
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
AFFECTED_FILL = IMPRINT_PALETTE[0]

# Constants: canvas, the notation's sex values, and the layout in person widths
WIDTH, HEIGHT, MARGIN = 3200, 1800, 30
TITLE = "Hereditary Hearing Loss · pedigree-genetic · python · pygal · anyplot.ai"
TITLE_FONT = round(66 * 67 / len(TITLE))
PLOT_W = WIDTH - 2 * MARGIN
PLOT_H = HEIGHT - 2 * MARGIN - (TITLE_FONT + 10)
TEXT_FONT = 44  # person numbers, generation numerals and key text
MALE, FEMALE = "male", "female"  # any other sex value is drawn as a diamond
HALF = 0.3  # half the width of a symbol; one unit is the gap between two siblings
ROW = 2.2  # vertical distance between two generations
FAMILY_GAP = 1.5  # space between two people who are neither partners nor siblings


def roman(number):
    """Roman numeral of a generation number."""
    numerals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    text = ""
    for value, letters in numerals:
        while number >= value:
            text, number = text + letters, number - value
    return text


def symbol(sex, x, y):
    """Closed outline of a pedigree symbol: square for males, circle for females, diamond otherwise."""
    if sex == MALE:
        return [
            (x - HALF, y - HALF),
            (x - HALF, y + HALF),
            (x + HALF, y + HALF),
            (x + HALF, y - HALF),
            (x - HALF, y - HALF),
        ]
    if sex == FEMALE:
        return [(x + HALF * math.cos(a * math.pi / 24), y + HALF * math.sin(a * math.pi / 24)) for a in range(49)]
    k = HALF * 1.25
    return [(x, y - k), (x - k, y), (x, y + k), (x + k, y), (x, y - k)]


# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Hereditary hearing loss"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("family.csv")
# An invented family seen at a city audiology clinic; the trait is autosomal dominant
family = [
    ("I-1", None, None, "male", True, True, False),
    ("I-2", None, None, "female", False, True, False),
    ("II-1", None, None, "male", False, False, False),
    ("II-2", "I-1", "I-2", "female", True, False, False),
    ("II-3", "I-1", "I-2", "male", False, False, False),
    ("II-4", None, None, "female", False, False, False),
    ("II-5", "I-1", "I-2", "male", True, False, False),
    ("II-6", None, None, "female", False, False, False),
    ("III-1", None, None, "male", False, False, False),
    ("III-2", "II-1", "II-2", "female", True, False, True),
    ("III-3", "II-1", "II-2", "male", True, False, False),
    ("III-4", "II-1", "II-2", "female", False, False, False),
    ("III-5", "II-3", "II-4", "female", False, False, False),
    ("III-6", "II-3", "II-4", "male", False, False, False),
    ("III-7", "II-5", "II-6", "female", False, False, False),
    ("III-8", "II-5", "II-6", "male", True, False, False),
    ("III-9", None, None, "female", False, False, False),
    ("IV-1", "III-1", "III-2", "male", True, False, False),
    ("IV-2", "III-1", "III-2", "female", False, False, False),
    ("IV-3", "III-1", "III-2", "unknown", False, True, False),
    ("IV-4", "III-8", "III-9", "female", True, False, False),
    ("IV-5", "III-8", "III-9", "male", False, False, False),
]
df = pd.DataFrame(family, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above; rows stay in the table's order, which is birth order
n = len(df)
ids = df[PERSON].astype("string")
row_of = {pid: i for i, pid in reversed(list(enumerate(ids))) if not pd.isna(pid)}
father = df[FATHER].astype("string").map(row_of).fillna(-1).astype(int).to_numpy()
mother = df[MOTHER].astype("string").map(row_of).fillna(-1).astype(int).to_numpy()
has_parents = (father >= 0) & (mother >= 0)
sex = df[SEX].astype("string").str.strip().str.lower().fillna("").to_numpy()
affected = df[AFFECTED].fillna(False).astype(bool).to_numpy()
deceased = df[DECEASED].fillna(False).astype(bool).to_numpy()
proband = df[PROBAND].fillna(False).astype(bool).to_numpy()

# Couples follow from shared children; each partner is the other's partner
couples = list(dict.fromkeys(zip(father[has_parents], mother[has_parents], strict=True)))
partner = {int(f): int(m) for f, m in couples} | {int(m): int(f) for f, m in couples}

# Generation: one below the parents; a partner without parents in the chart stands in the partner's row
generation = np.zeros(n, dtype=int)
for _ in range(n):
    for i in range(n):
        if has_parents[i]:
            generation[i] = max(generation[father[i]], generation[mother[i]]) + 1
        elif i in partner:
            generation[i] = generation[partner[i]]
generations = sorted(set(generation.tolist()))

# Each child stands under the middle of its parents, siblings side by side in birth order;
# a founder stands next to the partner, the male on the left, and nobody overlaps the person before
x = np.zeros(n)
number = np.zeros(n, dtype=int)
for gen in generations:
    row = [i for i in range(n) if generation[i] == gen]
    wanted = {}
    for i in row:
        if has_parents[i]:
            siblings = [j for j in row if has_parents[j] and father[j] == father[i] and mother[j] == mother[i]]
            middle = (x[father[i]] + x[mother[i]]) / 2
            wanted[i] = middle + siblings.index(i) - (len(siblings) - 1) / 2
    for i in row:
        if i not in wanted and partner.get(i) in wanted:
            wanted[i] = wanted[partner[i]] + (-1 if sex[i] == MALE else 1)
    for position, i in enumerate(row):
        number[i] = position + 1
        if position == 0:
            x[i] = wanted.get(i, 0.0)
            continue
        before = row[position - 1]
        together = partner.get(i) == before or (
            has_parents[i] and has_parents[before] and father[i] == father[before] and mother[i] == mother[before]
        )
        nearest = x[before] + (1.0 if together else FAMILY_GAP)
        x[i] = max(wanted.get(i, nearest), nearest)
y = -np.array([generations.index(g) for g in generation]) * ROW

# Visible window: the same scale on both axes, so squares stay square and circles round
left = x.min() - 1.3
key_x = x.max() + 1.5
right = key_x + 5.8
top = y.max() + 0.7
bottom = y.min() - 0.8
span_x = max(right - left, (top - bottom) * PLOT_W / PLOT_H)
span_y = span_x * PLOT_H / PLOT_W
top = top + (span_y - (top - bottom)) / 2
bottom = top - span_y
unit_px = PLOT_W / span_x

# Pedigree lines: a mating line per couple, a drop to one sibship line, a short drop to each child
lines = []
for f, m in couples:
    left_one, right_one = sorted([f, m], key=lambda i: x[i])
    middle = (x[f] + x[m]) / 2
    sibship_y = y[f] - ROW / 2
    children = [i for i in range(n) if has_parents[i] and father[i] == f and mother[i] == m]
    lines += [(x[left_one] + HALF, y[left_one]), (x[right_one] - HALF, y[right_one]), None]
    lines += [(middle, y[f]), (middle, sibship_y), None]
    lines += [(min(x[children].min(), middle), sibship_y), (max(x[children].max(), middle), sibship_y), None]
    for i in children:
        lift = HALF * (1.0 if sex[i] in (MALE, FEMALE) else 1.25)
        lines += [(x[i], sibship_y), (x[i], y[i] + lift), None]

# Key on the right: the same symbols as in the chart, with their meaning beside them
key_rows = [(s, False, False, False, s.capitalize()) for s in (MALE, FEMALE) if s in sex]
if any(s not in (MALE, FEMALE) for s in sex):
    key_rows.append(("", False, False, False, "Sex unknown"))
key_rows.append((MALE, True, False, False, f"Affected ({AFFECTED.lower()})"))
if deceased.any():
    key_rows.append((MALE, False, True, False, DECEASED))
if proband.any():
    key_rows.append((MALE, False, False, True, PROBAND))
key_items = [(key_x, y.max() - i * 1.0, s, a, d, p) for i, (s, a, d, p, _) in enumerate(key_rows)]

# Symbols for every person and every key row: outline, fill when affected, slash when deceased, arrow at the proband
marked = list(zip(x, y, sex, affected, deceased, proband, strict=True))
outlines, fills = [], []
for sx, sy, s, is_affected, is_deceased, is_proband in marked + key_items:
    outline = symbol(s, sx, sy)
    outlines += [*outline, None]
    if is_affected:
        fills.append((outline, AFFECTED_FILL))
    if is_deceased:
        # Slash in the outline ink, short enough to end clear of the family lines beside the symbol
        outlines += [(sx - HALF * 1.2, sy - HALF * 1.2), (sx + HALF * 1.2, sy + HALF * 1.2), None]
    if is_proband:
        tip = (sx + HALF * 1.25, sy - HALF * 1.25)
        lines += [(tip[0] + 0.45, tip[1] - 0.45), (tip[0] + 0.15, tip[1] - 0.15), None]
        fills.append(([tip, (tip[0] + 0.07, tip[1] - 0.3), (tip[0] + 0.3, tip[1] - 0.07), tip], INK_SOFT))


def text_at(tx, ty, text, tooltip=None):
    """A printed value whose baseline sits at (tx, ty); pygal draws it one font size right of and below its point."""
    shift = TEXT_FONT / unit_px
    return {"value": (tx - shift, ty + shift), "formatter": lambda *_: text, "label": tooltip or text}


numbers = [
    text_at(
        x[i],
        y[i] - HALF * 1.3 - TEXT_FONT / unit_px,
        str(number[i]),
        f"{ids[i]} · {sex[i] or 'sex unknown'} · " + ("affected" if affected[i] else "unaffected"),
    )
    for i in range(n)
]
romans = [text_at(left + 0.5, -k * ROW - TEXT_FONT / 3 / unit_px, roman(k + 1)) for k in range(len(generations))]
key_texts = [
    text_at(kx + 0.55, ky - TEXT_FONT / 3 / unit_px, row[-1])
    for (kx, ky, *_), row in zip(key_items, key_rows, strict=True)
]

# Chart: pygal XY series draw every line, outline and filled symbol
first_text = len(fills) + 2
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=PAGE_BG,
    major_guide_stroke_color=PAGE_BG,
    colors=tuple(color for _, color in fills) + (INK_SOFT, INK, INK, INK, INK),
    value_colors=(INK,) * first_text + (INK, INK_SOFT, INK),
    title_font_size=TITLE_FONT,
    value_font_size=TEXT_FONT,
    tooltip_font_size=36,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=8,
)
fill_css = "".join(f" .serie-{i} .line{{stroke:none}}" for i in range(len(fills)))
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    style=custom_style,
    title=TITLE,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(left, left + span_x),
    range=(bottom, top),
    print_values=True,
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.axis{{display:none}}{fill_css}",
        f"inline:.text-overlay text.value{{text-anchor:middle}}"
        f" .text-overlay .serie-{first_text + 2} text.value{{text-anchor:start}}",
    ],
)
for shape, _ in fills:
    chart.add(None, shape, fill=True, show_dots=False, allow_interruptions=False)
chart.add(None, lines, stroke_style={"width": 7, "linecap": "butt"}, show_dots=False)
chart.add(None, outlines, stroke_style={"width": 8, "linejoin": "miter"}, show_dots=False)
chart.add(None, numbers, stroke=False, dots_size=0)
chart.add(None, romans, stroke=False, dots_size=0)
chart.add(None, key_texts, stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
