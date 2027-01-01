""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one trait colour fills the affected symbols

# Constants: pedigree notation
SEX_SHAPES = {"male": "square", "female": "circle", "unknown": "diamond"}
STATUS_LABELS = {True: "Affected (filled)", False: "Unaffected (open)"}
DECEASED_MARK = "Deceased"
PROBAND_MARK = "Proband"
# Vega symbol paths in the unit square from -1 to 1: a slash longer than the symbol, an arrow pointing up-right
MARK_PATHS = {DECEASED_MARK: "M-1.55,1.55L1.55,-1.55", PROBAND_MARK: "M-1,1L0.85,-0.85M1,-1L0.15,-0.8M1,-1L0.8,-0.15"}
ARROW_OFFSET = 27  # px from the symbol centre, down and to the left, where the proband arrow sits
SYMBOL_SIZE = 1000  # area in px², one common size for every symbol
UNIT_GAP = 1.6  # space between neighbouring families of a row, in symbol spacings


def int_to_roman(number):
    out = ""
    for value, numeral in ((50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        count, number = divmod(number, value)
        out += numeral * count
    return out


# Columns: set these to your table's column names
ANIMAL = "Animal"  # role: person_id
SIRE = "Sire"  # role: father_id
DAM = "Dam"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Red coat"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("herd_pedigree.csv")
# An invented dairy herd in which a recessive red coat appears among black-and-white cattle
rows = [
    ("I-1", None, None, "male", False, True, False),
    ("I-2", None, None, "female", False, True, False),
    ("II-1", None, None, "male", False, True, False),
    ("II-2", "I-1", "I-2", "female", True, False, False),
    ("II-3", "I-1", "I-2", "male", False, False, False),
    ("II-4", None, None, "female", False, False, False),
    ("II-5", "I-1", "I-2", "female", False, False, False),
    ("III-1", None, None, "male", False, False, False),
    ("III-2", "II-1", "II-2", "female", False, False, False),
    ("III-3", "II-1", "II-2", "male", True, False, False),
    ("III-4", "II-3", "II-4", "unknown", False, True, False),
    ("III-5", "II-3", "II-4", "female", False, False, False),
    ("III-6", "II-3", "II-4", "male", True, False, False),
    ("III-7", None, None, "female", False, False, False),
    ("IV-1", "III-1", "III-2", "female", True, False, False),
    ("IV-2", "III-1", "III-2", "male", False, False, False),
    ("IV-3", "III-1", "III-2", "female", False, False, False),
    ("IV-4", "III-6", "III-7", "male", True, False, True),
    ("IV-5", "III-6", "III-7", "female", False, False, False),
]
df = pd.DataFrame(rows, columns=[ANIMAL, SIRE, DAM, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Parents count only when they are in the chart
people = df.copy()
people["id"] = people[ANIMAL].astype(str).str.strip()
known = set(people["id"])
people["father"] = people[SIRE].astype("string").str.strip().where(lambda s: s.isin(known))
people["mother"] = people[DAM].astype("string").str.strip().where(lambda s: s.isin(known))
people["has_parents"] = people["father"].notna() | people["mother"].notna()
people["family"] = people["father"].fillna("") + "×" + people["mother"].fillna("")

# Couples follow from shared children
couples = people.loc[people["father"].notna() & people["mother"].notna(), ["father", "mother"]].drop_duplicates()
partner = dict(zip(couples["father"], couples["mother"], strict=True))
partner.update(zip(couples["mother"], couples["father"], strict=True))
family_of = dict(zip(people["id"], people["family"], strict=True))
with_parents = dict(zip(people["id"], people["has_parents"], strict=True))

# Generation from descent: one row below the parents, a partner who married in shares the other's row
generation_of = dict.fromkeys(people["id"], 0)
for _ in range(len(people)):
    for pid, father, mother in zip(people["id"], people["father"], people["mother"], strict=True):
        parents = [p for p in (father, mother) if pd.notna(p)]
        if parents:
            generation_of[pid] = max(generation_of[p] for p in parents) + 1
        elif pid in partner and with_parents[partner[pid]]:
            generation_of[pid] = generation_of[partner[pid]]
people["generation"] = people["id"].map(generation_of)

# Siblings and partners keep the table's order, which is birth order within each row
people = people.sort_values("generation", kind="stable").reset_index(drop=True)
people["number"] = people.groupby("generation").cumcount() + 1

# A row is a sequence of units: a sibship together with the partners who married in
units = []
for pid, has_parents in zip(people["id"], people["has_parents"], strict=True):
    mate = partner.get(pid)
    if has_parents:
        units.append(family_of[pid])
    elif mate is not None and with_parents[mate]:
        units.append(family_of[mate])
    elif mate is not None:
        units.append("×".join(sorted([pid, mate])))
    else:
        units.append(pid)
people["unit"] = units

# Top-down layout: each sibship centred under its parents, families pushed apart left to right
x_of = {}
for _, row in people.groupby("generation", sort=True):
    cursor = None
    for _, members in row.groupby("unit", sort=False):
        offsets = np.arange(len(members), dtype=float)
        children = members["has_parents"].to_numpy()
        if children.any():
            first = members.loc[children].iloc[0]
            parent_x = [x_of[p] for p in (first["father"], first["mother"]) if p in x_of]
            start = np.mean(parent_x) - offsets[children].mean()
        else:
            start = 0.0 if cursor is None else cursor + UNIT_GAP
        if cursor is not None:
            start = max(start, cursor + UNIT_GAP)
        for pid, offset in zip(members["id"], offsets, strict=True):
            x_of[pid] = start + offset
        cursor = start + offsets[-1]
people["x"] = people["id"].map(x_of)

# Mating, descent, sibship and child lines, all horizontal or vertical
segments = []
for (father, mother), kids in people[people["has_parents"]].groupby(["father", "mother"], sort=False, dropna=False):
    parents = [p for p in (father, mother) if pd.notna(p)]
    parent_xs = [x_of[p] for p in parents]
    y_parents = generation_of[parents[0]]
    mid = float(np.mean(parent_xs))
    y_sibship = y_parents + 0.5
    if pd.notna(father) and pd.notna(mother):
        segments.append((min(parent_xs), y_parents, max(parent_xs), y_parents))
    segments.append((mid, y_parents, mid, y_sibship))
    segments.append((min(kids["x"].min(), mid), y_sibship, max(kids["x"].max(), mid), y_sibship))
    segments.extend((kx, y_sibship, kx, ky) for kx, ky in zip(kids["x"], kids["generation"], strict=True))
lines = pd.DataFrame(segments, columns=["x", "y", "x2", "y2"])

# Symbols: shape from sex, fill from the trait
people["status"] = people[AFFECTED].map(STATUS_LABELS)
people["sex_key"] = (
    people[SEX].astype(str).str.lower().where(people[SEX].astype(str).str.lower().isin(SEX_SHAPES), "unknown")
)

# Hover text: a parent the table does not give reads "no value yet" instead of null
for parent_col in (SIRE, DAM):
    people[parent_col] = people[parent_col].astype("object").where(people[parent_col].notna(), "no value yet")

# Markings: a slash across each deceased symbol, an arrow at the proband
deceased = people[people[DECEASED].fillna(False).astype(bool)].assign(marking=DECEASED_MARK)
proband = people[people[PROBAND].fillna(False).astype(bool)].assign(marking=PROBAND_MARK)
markings = pd.concat([deceased, proband])[["x", "generation", "marking"]]

generations = sorted(people["generation"].unique())
roman_labels = "[" + ",".join(f"'{int_to_roman(g + 1)}'" for g in range(max(generations) + 1)) + "]"
x_scale = alt.Scale(domain=[people["x"].min() - 0.6, people["x"].max() + 0.6], nice=False, zero=False)
y_scale = alt.Scale(domain=[min(generations) - 0.35, max(generations) + 0.45], reverse=True, nice=False, zero=False)
y_axis = alt.Axis(
    values=generations,
    labelExpr=f"{roman_labels}[datum.value]",
    title="Generation",
    labelFontSize=16,
    labelFontWeight="bold",
    labelPadding=14,
    domain=False,
    ticks=False,
    grid=False,
)

link_layer = (
    alt.Chart(lines)
    .mark_rule(color=INK_SOFT, strokeWidth=2.5)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("y", type="quantitative", scale=y_scale, axis=y_axis),
        x2="x2",
        y2="y2",
    )
)

symbol_layer = (
    alt.Chart(people)
    .mark_point(filled=True, size=SYMBOL_SIZE, stroke=INK, strokeWidth=2.5, opacity=1)
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("generation", type="quantitative", scale=y_scale, axis=y_axis),
        shape=alt.Shape(
            "sex_key",
            type="nominal",
            title=SEX,
            scale=alt.Scale(domain=list(SEX_SHAPES), range=list(SEX_SHAPES.values())),
            legend=alt.Legend(
                labelExpr="upper(slice(datum.label, 0, 1)) + slice(datum.label, 1)",
                symbolFillColor=PAGE_BG,
                symbolStrokeColor=INK,
                symbolStrokeWidth=2,
                orient="right",
            ),
        ),
        fill=alt.Fill(
            "status",
            type="nominal",
            title=AFFECTED,
            scale=alt.Scale(domain=list(STATUS_LABELS.values()), range=[BRAND, PAGE_BG]),
            legend=alt.Legend(symbolType="square", symbolStrokeColor=INK, symbolStrokeWidth=2, orient="right"),
        ),
        tooltip=[
            alt.Tooltip(ANIMAL.translate(ESCAPE), title=ANIMAL),
            alt.Tooltip(SIRE.translate(ESCAPE), title=SIRE),
            alt.Tooltip(DAM.translate(ESCAPE), title=DAM),
            alt.Tooltip(SEX.translate(ESCAPE), title=SEX),
            alt.Tooltip("status", title=AFFECTED),
        ],
    )
)

number_layer = (
    alt.Chart(people)
    .mark_text(dy=31, fontSize=13, color=INK_SOFT, baseline="top")
    .encode(
        x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("generation", type="quantitative", scale=y_scale, axis=y_axis),
        text=alt.Text("number", type="quantitative"),
    )
)

marking_shape = alt.Shape(
    "marking",
    type="nominal",
    title="Marking",
    scale=alt.Scale(domain=list(MARK_PATHS), range=list(MARK_PATHS.values())),
    legend=alt.Legend(symbolStrokeColor=INK, symbolStrokeWidth=2.5, symbolSize=300, labelOffset=14, orient="right"),
)
marking_layer = alt.layer(
    *(
        alt.Chart(markings[markings["marking"] == mark])
        .mark_point(filled=False, size=SYMBOL_SIZE, stroke=INK, strokeWidth=3, opacity=1, xOffset=dx, yOffset=dy)
        .encode(
            x=alt.X("x", type="quantitative", scale=x_scale, axis=None),
            y=alt.Y("generation", type="quantitative", scale=y_scale, axis=y_axis),
            shape=marking_shape,
        )
        for mark, dx, dy in ((DECEASED_MARK, 0, 0), (PROBAND_MARK, -ARROW_OFFSET, ARROW_OFFSET))
    )
)

title = "Red Coat Colour in a Dairy Herd · pedigree-genetic · python · altair · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

chart = (
    alt.layer(link_layer, symbol_layer, number_layer, marking_layer)
    .resolve_scale(shape="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight="bold", anchor="start", offset=14),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(labelColor=INK, titleColor=INK, titleFontSize=12, titleFontWeight="normal", titlePadding=12)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        symbolSize=260,
        padding=10,
        rowPadding=6,
        offset=18,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
