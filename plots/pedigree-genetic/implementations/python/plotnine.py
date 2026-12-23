""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_identity,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 fills the affected symbols
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SYMBOL_SHAPES = {"male": "square", "female": "circle"}  # any other sex is a diamond
R = 0.3  # half-width of a symbol in layout units
ROW_GAP = 1.7  # vertical distance between generations
ROMAN = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def to_roman(n):
    """Roman numeral of a generation number, such as 3 -> 'III'."""
    out = ""
    for value, numeral in ROMAN:
        out += numeral * (n // value)
        n %= value
    return out


# Columns: set these to your table's column names
PERSON = "Animal"  # role: person_id
FATHER = "Sire"  # role: father_id
MOTHER = "Dam"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Polled"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("pedigree.csv")
# An invented beef-cattle breeding line sold at auction; polled (hornless) is a dominant trait
df = pd.DataFrame(
    [
        ("I-1", "", "", "male", True, True, False),
        ("I-2", "", "", "female", False, True, False),
        ("II-1", "I-1", "I-2", "male", True, False, False),
        ("II-2", "", "", "female", False, False, False),
        ("II-3", "I-1", "I-2", "female", False, False, False),
        ("II-4", "", "", "male", False, True, False),
        ("II-5", "I-1", "I-2", "female", True, False, False),
        ("III-1", "II-1", "II-2", "female", False, False, False),
        ("III-2", "II-1", "II-2", "male", True, False, False),
        ("III-3", "", "", "female", False, False, False),
        ("III-4", "", "", "male", False, False, False),
        ("III-5", "II-4", "II-5", "female", True, False, False),
        ("III-6", "II-4", "II-5", "male", False, False, False),
        ("III-7", "II-4", "II-5", "unknown", False, True, False),
        ("IV-1", "III-2", "III-3", "male", True, False, False),
        ("IV-2", "III-2", "III-3", "female", False, False, False),
        ("IV-3", "III-2", "III-3", "female", True, False, True),
        ("IV-4", "III-4", "III-5", "female", True, False, False),
        ("IV-5", "III-4", "III-5", "male", False, False, False),
    ],
    columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND],
)

# Plot: reads only df and the constants above
people = df.copy()
people[PERSON] = people[PERSON].astype("string").str.strip()
people = people.dropna(subset=[PERSON]).drop_duplicates(PERSON).reset_index(drop=True)
ids = set(people[PERSON])
for col in (FATHER, MOTHER):
    people[col] = people[col].astype("string").str.strip()
    people.loc[~people[col].isin(ids), col] = pd.NA
for col in (AFFECTED, DECEASED, PROBAND):
    people[col] = people[col].fillna(False).astype(bool)
people[SEX] = people[SEX].astype("string").str.strip().str.lower().fillna("unknown")
has_parents = people[FATHER].notna() & people[MOTHER].notna()
couples = people[has_parents].groupby([FATHER, MOTHER], sort=False)[PERSON].apply(list)
partner = {}
for father, mother in couples.index:
    partner[father], partner[mother] = mother, father

# Generations follow from descent: a child sits one row below its parents, a partner beside its mate
gen_of = dict.fromkeys(people[PERSON], 1)
linked = people[has_parents]
parents_of = {p: (f, m) for p, f, m in zip(linked[PERSON], linked[FATHER], linked[MOTHER], strict=True)}
for _ in range(len(people)):
    for person in people[PERSON]:
        if person in parents_of:
            gen_of[person] = max(gen_of[p] for p in parents_of[person]) + 1
        elif person in partner:
            gen_of[person] = max(gen_of[person], gen_of[partner[person]])
people["gen"] = people[PERSON].map(gen_of)
people = people.sort_values("gen", kind="stable").reset_index(drop=True)
people["rank"] = people.groupby("gen").cumcount()

# Layout: each sibship centred under its parents, partners beside each other, rows swept left to right
x_of = {}
for _, row in people.groupby("gen", sort=True):
    rank = dict(zip(row[PERSON], row["rank"], strict=True))
    desired = {}
    for (father, mother), kids in couples.items():
        kids = [k for k in kids if k in rank]
        if kids and father in x_of and mother in x_of:
            mid = (x_of[father] + x_of[mother]) / 2
            first, last = rank[kids[0]], rank[kids[-1]]
            for k in kids:
                desired[k] = mid - (last - first) / 2 + rank[k] - first
    for person in row[PERSON]:
        mate = partner.get(person)
        if person not in desired and mate in desired:
            desired[person] = desired[mate] + rank[person] - rank[mate]
    cursor = None
    for person in row[PERSON]:
        x = desired.get(person, cursor if cursor is not None else 0.0)
        x = x if cursor is None else max(x, cursor)
        x_of[person] = x
        cursor = x + 1
people["x"] = people[PERSON].map(x_of)
people["y"] = -people["gen"] * ROW_GAP
y_of = dict(zip(people[PERSON], people["y"], strict=True))

# Lines of descent: mating line, drop to the sibship line, short drop to each child
lines = []
for (father, mother), kids in couples.items():
    y = y_of[father]
    mid = (x_of[father] + x_of[mother]) / 2
    sib_y = y - ROW_GAP / 2
    kid_x = [x_of[k] for k in kids]
    lines.append((x_of[father], y, x_of[mother], y))
    lines.append((mid, y, mid, sib_y))
    lines.append((min(kid_x + [mid]), sib_y, max(kid_x + [mid]), sib_y))
    lines += [(kx, sib_y, kx, y_of[k] + R) for k, kx in zip(kids, kid_x, strict=True)]
lines = pd.DataFrame(lines, columns=["x", "y", "xend", "yend"])


def symbol_outline(sex, cx, cy, r):
    """Vertices of the pedigree symbol for one sex at one common size."""
    shape = SYMBOL_SHAPES.get(str(sex).lower(), "diamond")
    if shape == "square":
        return [cx - r, cx + r, cx + r, cx - r], [cy - r, cy - r, cy + r, cy + r]
    if shape == "circle":
        t = np.linspace(0, 2 * np.pi, 60)
        return list(cx + r * np.cos(t)), list(cy + r * np.sin(t))
    d = r * 1.25
    return [cx, cx + d, cx, cx - d], [cy - d, cy, cy + d, cy]


# Key: one entry per marking the chart uses, drawn with the same geometry as the chart
right = people["x"].max()
top = people["y"].max()
key_x = right + 1.6
key_rows = [
    (s, False, False, False, s.capitalize() if s in SYMBOL_SHAPES else "Unknown sex") for s in people[SEX].unique()
]
base = key_rows[0][0]
key_rows += [(base, True, False, False, AFFECTED), (base, False, False, False, f"Not {AFFECTED.lower()}")]
if people[DECEASED].any():
    key_rows.append((base, False, True, False, DECEASED))
if people[PROBAND].any():
    key_rows.append((base, True, False, True, PROBAND))
key_step = (top - people["y"].min()) / max(len(key_rows) - 1, 1)
key = pd.DataFrame(key_rows, columns=["sex", "affected", "deceased", "proband", "label"])
key["x"] = key_x
key["y"] = top - key.index * min(key_step, 3.5 * R)

marks = pd.concat(
    [
        pd.DataFrame(
            {
                "id": people[PERSON],
                "sex": people[SEX],
                "affected": people[AFFECTED],
                "deceased": people[DECEASED],
                "proband": people[PROBAND],
                "x": people["x"],
                "y": people["y"],
            }
        ),
        key.drop(columns="label").assign(id=[f"key-{i}" for i in key.index]),
    ],
    ignore_index=True,
)
outlines = []
for m in marks.itertuples():
    xs, ys = symbol_outline(m.sex, m.x, m.y, R)
    fill = IMPRINT_PALETTE[0] if m.affected else ELEVATED_BG
    outlines.append(pd.DataFrame({"x": xs, "y": ys, "id": m.id, "fill": fill}))
outlines = pd.concat(outlines, ignore_index=True)

dead = marks[marks["deceased"]]
slashes = pd.DataFrame(
    {"x": dead["x"] - 1.5 * R, "y": dead["y"] - 1.5 * R, "xend": dead["x"] + 1.5 * R, "yend": dead["y"] + 1.5 * R}
)
pro = marks[marks["proband"]]
pointers = pd.DataFrame(
    {"x": pro["x"] - 2.6 * R, "y": pro["y"] - 2.4 * R, "xend": pro["x"] - 1.15 * R, "yend": pro["y"] - 1.0 * R}
)

numbers = people.assign(label=(people["rank"] + 1).astype(str), y=people["y"] - R - 0.12)
rows = people.groupby("gen")["y"].first()
generations = pd.DataFrame({"x": people["x"].min() - 1.3, "y": rows.to_numpy(), "label": rows.index.map(to_roman)})
key_labels = key.assign(x=key_x + 2 * R)
x_limits = (generations["x"].min() - 0.5, key_labels["x"].max() + 0.2 * key["label"].str.len().max())

title = "Polled Cattle Breeding Line · pedigree-genetic · python · plotnine · anyplot.ai"
title_size = round(12 * 67 / len(title)) if len(title) > 67 else 12

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=lines, color=INK_SOFT, size=0.7)
    + geom_polygon(aes(x="x", y="y", group="id", fill="fill"), data=outlines, color=INK, size=0.8)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=slashes, color=INK, size=0.9)
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=pointers,
        color=INK,
        size=0.9,
        arrow=arrow(length=0.08, type="closed", angle=25),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=numbers, color=INK_SOFT, size=8, va="top")
    + geom_text(aes(x="x", y="y", label="label"), data=generations, color=INK, size=12, fontweight="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=key_labels, color=INK_SOFT, size=8.5, ha="left")
    + scale_fill_identity()
    + coord_fixed(ratio=1, xlim=x_limits, expand=True)
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center", margin={"b": 8}),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
