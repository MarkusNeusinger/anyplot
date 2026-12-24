""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-24
"""

import math
import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, NormalHead, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: affected people take position 1, the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: standard pedigree notation
SEX_MARKER = {"male": "square", "female": "circle"}  # any other value is drawn as unknown sex
SEX_NAME = {"male": "Male", "female": "Female"}
SYMBOL_PX = 92  # one common symbol size for every person
DIAMOND_SCALE = 1.3  # a diamond's area looks smaller than a square's at the same size
LABEL_GAP_PX = 16  # clear space between a symbol's lower edge and its number
SIBSHIP_DROP = 0.45  # height of the sibship line above the children's row, in row units
FAMILY_GAP = 1.6  # least gap between two families in a row, in person slots

# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Affected"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("family.csv")
# An invented family referred for familial hypercholesterolemia (autosomal dominant)
rows = [
    ("I-1", "", "", "male", True, True, False),
    ("I-2", "", "", "female", False, True, False),
    ("II-1", "I-1", "I-2", "male", True, True, False),
    ("II-2", "", "", "female", False, False, False),
    ("II-3", "I-1", "I-2", "female", False, False, False),
    ("II-4", "", "", "male", False, True, False),
    ("II-5", "I-1", "I-2", "female", True, False, False),
    ("III-1", "II-1", "II-2", "male", True, False, False),
    ("III-2", "", "", "female", False, False, False),
    ("III-3", "II-1", "II-2", "female", False, False, False),
    ("III-4", "II-4", "II-5", "male", False, False, False),
    ("III-5", "", "", "male", False, False, False),
    ("III-6", "II-4", "II-5", "female", True, False, False),
    ("III-7", "II-4", "II-5", "male", True, False, False),
    ("IV-1", "III-1", "III-2", "female", True, False, False),
    ("IV-2", "III-1", "III-2", "male", False, False, False),
    ("IV-3", "III-1", "III-2", "unknown", False, False, False),
    ("IV-4", "III-5", "III-6", "male", True, False, True),
    ("IV-5", "III-5", "III-6", "female", False, False, False),
    ("IV-6", "III-5", "III-6", "female", True, False, False),
]
df = pd.DataFrame(rows, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
people = df.copy()
people[PERSON] = people[PERSON].astype(str)
for col in (FATHER, MOTHER):
    people[col] = people[col].fillna("").astype(str).where(people[col].fillna("").astype(str).isin(people[PERSON]), "")
for col in (AFFECTED, DECEASED, PROBAND):
    people[col] = people[col].astype("boolean").fillna(False).astype(bool)
people["generation"] = people[PERSON].str.split("-").str[0]
people["number"] = pd.to_numeric(people[PERSON].str.split("-").str[-1], errors="coerce")
generations = list(people["generation"].unique())
people["row"] = people["generation"].map({g: i for i, g in enumerate(generations)})
people = people.sort_values(["row", "number"], kind="stable").reset_index(drop=True)
people["has_parents"] = (people[FATHER] != "") & (people[MOTHER] != "")
people.loc[~people["has_parents"], [FATHER, MOTHER]] = ""  # a couple needs both partners in the chart

# Couples follow from shared children; each person has at most one partner
couples = people.loc[people["has_parents"], [FATHER, MOTHER]].drop_duplicates()
partner = dict(zip(couples[FATHER], couples[MOTHER], strict=True)) | dict(
    zip(couples[MOTHER], couples[FATHER], strict=True)
)
parents_of = dict(zip(people[PERSON], zip(people[FATHER], people[MOTHER], strict=True), strict=True))

# Layout: each row in ID order, every family block centred under its parents' mating line
x_of = {}
for row in range(len(generations)):
    members = people.loc[people["row"] == row, PERSON].tolist()
    keys = []
    for pid in members:
        mate = partner.get(pid, "")
        if parents_of[pid][0]:
            keys.append(parents_of[pid])
        elif mate in parents_of and parents_of[mate][0]:
            keys.append(parents_of[mate])
        else:
            keys.append(tuple(sorted((pid, mate))))
    blocks = [[members[0]]] if members else []
    for prev_key, key, pid in zip(keys, keys[1:], members[1:], strict=False):
        if key == prev_key:
            blocks[-1].append(pid)
        else:
            blocks.append([pid])
    cursor = -math.inf
    for block in blocks:
        father, mother = (
            parents_of[block[0]] if parents_of[block[0]][0] else parents_of.get(partner.get(block[0]), ("", ""))
        )
        centre = (x_of[father] + x_of[mother]) / 2 if father in x_of and mother in x_of else 0.0
        start = max(centre - (len(block) - 1) / 2, cursor + FAMILY_GAP)
        for k, pid in enumerate(block):
            x_of[pid] = start + k
        cursor = start + len(block) - 1
people["x"] = people[PERSON].map(x_of)
people["y"] = -people["row"].astype(float)
y_of = dict(zip(people[PERSON], people["y"], strict=True))

# Lines: mating line, descent line, sibship line and a drop to each child, all at right angles
seg_x0, seg_y0, seg_x1, seg_y1 = [], [], [], []
for father, mother in couples.itertuples(index=False):
    kids = people[(people[FATHER] == father) & (people[MOTHER] == mother)]
    mid_x, couple_y = (x_of[father] + x_of[mother]) / 2, y_of[father]
    sib_y = kids["y"].max() + SIBSHIP_DROP
    seg_x0 += [x_of[father], mid_x, min(kids["x"].min(), mid_x)]
    seg_x1 += [x_of[mother], mid_x, max(kids["x"].max(), mid_x)]
    seg_y0 += [couple_y, couple_y, sib_y]
    seg_y1 += [couple_y, sib_y, sib_y]
    seg_x0 += kids["x"].tolist()
    seg_x1 += kids["x"].tolist()
    seg_y0 += [sib_y] * len(kids)
    seg_y1 += kids["y"].tolist()

# Ranges from the data: room for the Roman numerals at the left and the legend at the right
x_lo, x_hi = people["x"].min() - 1.4, people["x"].max() + 3.3
y_lo, y_hi = people["y"].min() - 0.55, people["y"].max() + 0.5
border_left, border_right, border_top, border_bottom = 60, 60, 130, 40
px_x = (3200 - border_left - border_right) / (x_hi - x_lo)
px_y = (1800 - border_top - border_bottom) / (y_hi - y_lo)

title = "Familial Hypercholesterolemia · pedigree-genetic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(x_lo, x_hi),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,
    min_border_left=border_left,
    min_border_right=border_right,
    min_border_top=border_top,
    min_border_bottom=border_bottom,
)
p.segment(x0=seg_x0, y0=seg_y0, x1=seg_x1, y1=seg_y1, line_color=INK, line_width=4)

# Symbols: shape by sex, filled when affected and open when not
legend_rows = []
symbol_renderers = []
people["symbol_px"] = SYMBOL_PX * people[SEX].isin(SEX_MARKER).map({True: 1.0, False: DIAMOND_SCALE})
for sex_value in [*SEX_MARKER, None]:
    is_sex = ~people[SEX].isin(SEX_MARKER) if sex_value is None else people[SEX] == sex_value
    for affected in (False, True):
        rows_here = people[is_sex & (people[AFFECTED] == affected)]
        if rows_here.empty:
            continue
        renderer = p.scatter(
            x="x",
            y="y",
            source=ColumnDataSource(rows_here),
            marker="diamond" if sex_value is None else SEX_MARKER[sex_value],
            size="symbol_px",
            fill_color=IMPRINT_PALETTE[0] if affected else PAGE_BG,
            line_color=INK,
            line_width=5,
        )
        symbol_renderers.append(renderer)
        name = "Unknown sex" if sex_value is None else SEX_NAME[sex_value]
        legend_rows.append(
            {
                "label": f"{name}, {'affected' if affected else 'unaffected'}",
                "marker": "diamond" if sex_value is None else SEX_MARKER[sex_value],
                "scale": DIAMOND_SCALE if sex_value is None else 1.0,
                "fill": IMPRINT_PALETTE[0] if affected else PAGE_BG,
            }
        )

n_symbols = len(legend_rows)  # the legend lists these first, then the deceased line, then the proband arrow

# Deceased: a diagonal line across the symbol
dead = people[people[DECEASED]]
if not dead.empty:
    p.scatter(
        x="x",
        y="y",
        source=ColumnDataSource(dead),
        marker="dash",
        angle=math.pi / 4,
        size=SYMBOL_PX * 1.55,
        line_color=INK,
        line_width=6,
    )
    legend_rows.append({"label": "Deceased (diagonal line)"})

# Proband: one arrow from the lower left pointing at the symbol
proband = people[people[PROBAND]].head(1)
if not proband.empty:
    reach = SYMBOL_PX * 0.62
    tip_x = proband["x"].iloc[0] - reach / px_x * math.sqrt(0.5)
    tip_y = proband["y"].iloc[0] - reach / px_y * math.sqrt(0.5)
    tail = 110
    p.add_layout(
        Arrow(
            end=NormalHead(size=44, fill_color=INK, line_color=INK),
            x_start=tip_x - tail / px_x,
            y_start=tip_y - tail / px_y,
            x_end=tip_x,
            y_end=tip_y,
            line_color=INK,
            line_width=6,
        )
    )
    p.text(
        x=tip_x - tail / px_x,
        y=tip_y - tail / px_y,
        text=["P"],
        text_font_size="34pt",
        text_font_style="bold",
        text_color=INK,
        text_align="right",
        text_baseline="middle",
        x_offset=-12,
    )
    legend_rows.append({"label": f"Proband ({proband[PERSON].iloc[0]})"})

# Person numbers under each symbol, generation numerals at the left of each row
p.text(
    x="x",
    y="y",
    text="number_label",
    source=ColumnDataSource(
        people.assign(
            number_label=people[PERSON].str.split("-").str[-1], label_dy=people["symbol_px"] / 2 + LABEL_GAP_PX
        )
    ),
    text_font_size="32pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="top",
    y_offset="label_dy",
)
row_labels = people.groupby("row", sort=True).agg(y=("y", "first"), generation=("generation", "first"))
p.text(
    x=x_lo + 0.35,
    y="y",
    text="generation",
    source=ColumnDataSource(row_labels),
    text_font_size="46pt",
    text_font_style="bold",
    text_color=INK,
    text_align="left",
    text_baseline="middle",
)

p.add_tools(
    HoverTool(
        renderers=symbol_renderers,
        tooltips=[
            (PERSON, f"@{{{PERSON}}}"),
            (SEX, f"@{{{SEX}}}"),
            (AFFECTED, f"@{{{AFFECTED}}}"),
            (DECEASED, f"@{{{DECEASED}}}"),
        ],
    )
)

# Legend: drawn from the chart's own glyphs, because bokeh's legend draws every marker upright and every line flat,
# which would show the slanted deceased line and the slanted proband arrow wrongly
pad, sample_w, gap, pitch, title_h, char_px, edge = 26, 90, 20, 104, 64, 26, 30
box_w = 2 * pad + sample_w + gap + max(len(row["label"]) for row in legend_rows) * char_px
box_h = 2 * pad + title_h + len(legend_rows) * pitch
box_left = x_hi - (edge + box_w) / px_x
box_top = y_hi - edge / px_y
p.rect(
    x=box_left + box_w / 2 / px_x,
    y=box_top - box_h / 2 / px_y,
    width=box_w / px_x,
    height=box_h / px_y,
    fill_color=ELEVATED_BG,
    line_color=INK_SOFT,
    line_width=2,
)
p.text(
    x=box_left,
    y=box_top - (pad + title_h / 2) / px_y,
    text=["Pedigree symbols"],
    text_font_size="34pt",
    text_font_style="italic",
    text_color=INK,
    text_align="left",
    text_baseline="middle",
    x_offset=pad,
)
for i, row in enumerate(legend_rows):
    cx = box_left + (pad + sample_w / 2) / px_x
    cy = box_top - (pad + title_h + (i + 0.5) * pitch) / px_y
    if i < n_symbols:
        p.scatter(
            x=[cx],
            y=[cy],
            marker=row["marker"],
            size=SYMBOL_PX * 0.6 * row["scale"],
            fill_color=row["fill"],
            line_color=INK,
            line_width=5,
        )
    elif i == n_symbols and not dead.empty:
        p.scatter(
            x=[cx], y=[cy], marker="square", size=SYMBOL_PX * 0.6, fill_color=PAGE_BG, line_color=INK, line_width=5
        )
        p.scatter(
            x=[cx], y=[cy], marker="dash", angle=math.pi / 4, size=SYMBOL_PX * 0.6 * 1.55, line_color=INK, line_width=6
        )
    else:
        half = 34
        p.add_layout(
            Arrow(
                end=NormalHead(size=36, fill_color=INK, line_color=INK),
                x_start=cx - half / px_x,
                y_start=cy - half / px_y,
                x_end=cx + half / px_x,
                y_end=cy + half / px_y,
                line_color=INK,
                line_width=6,
            )
        )
    p.text(
        x=[box_left],
        y=[cy],
        text=[row["label"]],
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="left",
        text_baseline="middle",
        x_offset=pad + sample_w + gap,
    )

# Style

p.title.text_font_size = f"{round(50 * min(1.0, 67 / len(title)))}pt"
p.title.text_color = INK
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
