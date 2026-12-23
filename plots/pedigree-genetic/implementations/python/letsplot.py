""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_shape_manual,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the affected fill takes position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: pedigree notation and layout, in units of one person slot
SEX_SHAPES = {"Male": 22, "Female": 21, "Unknown": 23}  # square, circle, diamond; the male stands left of his partner
SIBLING_GAP = 0.7  # extra space between neighbouring sibling families
ROW_SPACING = 1.7  # vertical distance between generations
SYMBOL = 0.62  # symbol width
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50}


def roman_to_int(numeral):
    """Value of a Roman numeral such as 'III' or 'IV'."""
    values = [ROMAN.get(ch, 0) for ch in numeral.upper()]
    return sum(-v if v < nxt else v for v, nxt in zip(values, values[1:] + [0], strict=True))


# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "PTC non-taster"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("pedigree.csv")
# A class survey of PTC tasting in one invented family; non-tasting is autosomal recessive
rows = [
    ("I-1", "", "", "male", False, True, False),
    ("I-2", "", "", "female", True, True, False),
    ("II-1", "", "", "male", False, False, False),
    ("II-2", "I-1", "I-2", "female", False, False, False),
    ("II-3", "I-1", "I-2", "male", True, False, False),
    ("II-4", "", "", "female", False, False, False),
    ("II-5", "I-1", "I-2", "male", False, False, False),
    ("II-6", "", "", "male", False, False, False),
    ("II-7", "I-1", "I-2", "female", True, False, False),
    ("III-1", "II-1", "II-2", "male", False, False, False),
    ("III-2", "", "", "female", False, False, False),
    ("III-3", "II-1", "II-2", "female", True, False, True),
    ("III-4", "II-1", "II-2", "unknown", False, True, False),
    ("III-5", "II-3", "II-4", "female", True, False, False),
    ("III-6", "II-3", "II-4", "male", False, False, False),
    ("III-7", "", "", "female", False, False, False),
    ("III-8", "II-6", "II-7", "male", False, False, False),
    ("III-9", "II-6", "II-7", "female", False, False, False),
    ("IV-1", "III-1", "III-2", "male", False, False, False),
    ("IV-2", "III-1", "III-2", "female", True, False, False),
    ("IV-3", "III-6", "III-7", "male", False, False, False),
    ("IV-4", "III-6", "III-7", "female", True, False, False),
]
df = pd.DataFrame(rows, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
people = df.drop_duplicates(PERSON).dropna(subset=[PERSON]).copy()
people[PERSON] = people[PERSON].astype(str)
id_parts = people[PERSON].str.split("-", n=1, expand=True).reindex(columns=[0, 1])
people["gen_label"] = id_parts[0].fillna("")
people["gen"] = people["gen_label"].map(roman_to_int)
people["seat"] = pd.to_numeric(id_parts[1], errors="coerce")
people["sex_label"] = people[SEX].astype("string").str.capitalize().where(lambda s: s.isin(SEX_SHAPES), "Unknown")
people = people.sort_values(["gen", "seat"], kind="stable").set_index(PERSON, drop=False)
known = set(people.index)
father = people[FATHER].where(people[FATHER].isin(known))
mother = people[MOTHER].where(people[MOTHER].isin(known))
has_parents = father.notna() | mother.notna()

# Couples follow from shared children; each partner lists the other
partner = {}
for f, m in zip(father, mother, strict=True):
    if pd.notna(f) and pd.notna(m):
        partner.setdefault(f, m)
        partner.setdefault(m, f)

# Each blood relative (or founder) anchors a unit: the person, a married-in partner, and their children
members, children = {}, {}
for pid in people.index:
    if has_parents[pid] or not has_parents.get(partner.get(pid), False):
        if pid in members or pid in sum(members.values(), []):
            continue
        couple = [pid] + ([partner[pid]] if pid in partner else [])
        members[pid] = sorted(couple, key=lambda p: list(SEX_SHAPES).index(people.at[p, "sex_label"]))
        children[pid] = list(people.index[father.isin(couple) | mother.isin(couple)])

# Widths bottom-up, positions top-down: each family is centred over its children
width = {}
for pid in reversed(list(members)):
    kids = [k for k in children[pid] if k in width]
    block = sum(width[k] for k in kids) + SIBLING_GAP * max(len(kids) - 1, 0)
    width[pid] = max(len(members[pid]), block)

left = {}
cursor = 0.0
for pid in members:
    if not has_parents[pid]:
        left[pid] = cursor
        cursor += width[pid] + SIBLING_GAP
x_pos = {}
for pid in members:
    centre = left[pid] + width[pid] / 2
    for i, p in enumerate(members[pid]):
        x_pos[p] = centre + i - (len(members[pid]) - 1) / 2
    kids = [k for k in children[pid] if k in width]
    start = centre - (sum(width[k] for k in kids) + SIBLING_GAP * max(len(kids) - 1, 0)) / 2
    for k in kids:
        left[k] = start
        start += width[k] + SIBLING_GAP

people["x"] = people.index.map(x_pos)
people["y"] = -people["gen"] * ROW_SPACING
people["number"] = people["seat"].astype("Int64").astype("string")
people["status"] = people[AFFECTED].eq(True).map({True: "Affected (non-taster)", False: "Unaffected (taster)"})

# Mating, sibship and child lines, all at right angles
segments = []
for pid, couple in members.items():
    kids = [k for k in children[pid] if k in x_pos]
    xs = [x_pos[p] for p in couple]
    y = people.at[pid, "y"]
    if len(couple) > 1:
        segments.append((xs[0], y, xs[-1], y))
    if kids:
        mid_x, sib_y = sum(xs) / len(xs), y - ROW_SPACING / 2
        kid_xs = [x_pos[k] for k in kids]
        segments.append((mid_x, y, mid_x, sib_y))
        segments.append((min(kid_xs + [mid_x]), sib_y, max(kid_xs + [mid_x]), sib_y))
        segments += [(kx, sib_y, kx, people.at[k, "y"]) for k, kx in zip(kids, kid_xs, strict=True)]
lines = pd.DataFrame(segments, columns=["x", "y", "xend", "yend"])

half = SYMBOL * 0.75
deceased = people[people[DECEASED].eq(True)]
deceased = deceased.assign(
    x0=deceased["x"] - half, y0=deceased["y"] - half, x1=deceased["x"] + half, y1=deceased["y"] + half
)
proband = people[people[PROBAND].eq(True)]
proband = proband.assign(
    x0=proband["x"] - SYMBOL * 1.35,
    y0=proband["y"] - SYMBOL * 1.0,
    x1=proband["x"] - SYMBOL * 0.5,
    y1=proband["y"] - SYMBOL * 0.42,
)

# Key row under the last generation: the native legend draws segments as flat lines,
# so the markings are explained with the same diagonal and arrow the pedigree uses
key_y = people["y"].min() - ROW_SPACING * 0.75
cursor = people["x"].min() - SYMBOL / 2
key_half = SYMBOL * 0.4
key_text = []
if len(deceased):
    deceased = pd.concat(
        [
            deceased,
            pd.DataFrame(
                {"x0": [cursor], "y0": [key_y - key_half], "x1": [cursor + 2 * key_half], "y1": [key_y + key_half]}
            ),
        ]
    )
    key_text.append((cursor + 2 * key_half + 0.25, key_y, DECEASED))
    cursor += 2 * key_half + 2.0
if len(proband):
    proband = pd.concat(
        [
            proband,
            pd.DataFrame(
                {
                    "x0": [cursor],
                    "y0": [key_y - SYMBOL * 0.29],
                    "x1": [cursor + SYMBOL * 0.85],
                    "y1": [key_y + SYMBOL * 0.29],
                }
            ),
        ]
    )
    key_text.append((cursor + SYMBOL * 0.85 + 0.25, key_y, PROBAND))
key_labels = pd.DataFrame(key_text, columns=["x", "y", "label"])

rows_info = people.groupby("gen", sort=True).agg(gen_label=("gen_label", "first"), y=("y", "first")).reset_index()
rows_info["x"] = people["x"].min() - 1.3

title = "PTC Tasting in a Family · pedigree-genetic · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=lines, color=INK_SOFT, size=0.9)
    + geom_point(
        aes(x="x", y="y", shape="sex_label", fill="status"),
        data=people,
        color=INK,
        size=SYMBOL,
        size_unit="x",
        stroke=1.4,
        tooltips="none",
    )
    + geom_segment(aes(x="x0", y="y0", xend="x1", yend="y1"), data=deceased, color=INK, size=1.1)
    + geom_segment(
        aes(x="x0", y="y0", xend="x1", yend="y1"),
        data=proband,
        color=INK,
        size=1.3,
        arrow=arrow(length=9, type="closed", angle=25),
    )
    + geom_text(aes(x="x", y="y", label="label"), data=key_labels, color=INK_SOFT, size=6, hjust=0)
    + geom_text(
        aes(x="x", y="y", label="number"), data=people.assign(y=people["y"] - SYMBOL * 0.95), color=INK_SOFT, size=5.5
    )
    + geom_text(aes(x="x", y="y", label="gen_label"), data=rows_info, color=INK, size=7.5, fontface="bold")
    + scale_shape_manual(values=SEX_SHAPES, name=SEX)
    + scale_fill_manual(
        values={"Affected (non-taster)": IMPRINT_PALETTE[0], "Unaffected (taster)": PAGE_BG}, name="PTC tasting"
    )
    + guides(
        shape=guide_legend(override_aes={"fill": PAGE_BG, "color": INK, "size": 5}),
        fill=guide_legend(override_aes={"shape": 22, "color": INK, "size": 5}),
    )
    + coord_fixed(ratio=1)
    + labs(title=title)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_position="bottom",
        legend_box="horizontal",
        legend_direction="vertical",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
    )
)
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
