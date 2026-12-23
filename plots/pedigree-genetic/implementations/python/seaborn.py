""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 84/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one trait colour

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
SEX_MARKERS = {"male": "s", "female": "o"}  # any other value is drawn as a diamond (unknown sex)
SEX_LABELS = {"s": "Male", "o": "Female", "D": "Unknown sex"}
MARKER_AREA = {"s": 520, "o": 520, "D": 330}  # matplotlib's diamond is drawn larger, so it gets less area
TRAIT = "Congenital night blindness"

# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Affected"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("pedigree.csv")
# An invented family with autosomal dominant congenital stationary night blindness
rows = [
    ("I-1", None, None, "male", True, True, False),
    ("I-2", None, None, "female", False, True, False),
    ("II-1", "I-1", "I-2", "male", True, True, False),
    ("II-2", None, None, "female", False, False, False),
    ("II-3", "I-1", "I-2", "female", False, False, False),
    ("II-4", None, None, "male", False, True, False),
    ("II-5", "I-1", "I-2", "female", True, False, False),
    ("II-6", "I-1", "I-2", "male", False, False, False),
    ("III-1", "II-1", "II-2", "female", True, False, False),
    ("III-2", "II-1", "II-2", "male", False, False, False),
    ("III-3", "II-1", "II-2", "male", True, False, False),
    ("III-4", None, None, "female", False, False, False),
    ("III-5", "II-4", "II-5", "male", True, False, False),
    ("III-6", None, None, "female", False, False, False),
    ("III-7", "II-4", "II-5", "female", False, False, False),
    ("III-8", None, None, "male", False, False, False),
    ("III-9", "II-4", "II-5", "female", True, False, False),
    ("IV-1", "III-3", "III-4", "male", True, False, False),
    ("IV-2", "III-3", "III-4", "female", False, False, False),
    ("IV-3", "III-3", "III-4", "female", True, False, False),
    ("IV-4", "III-5", "III-6", "female", False, False, False),
    ("IV-5", "III-5", "III-6", "unknown", False, False, False),
    ("IV-6", "III-8", "III-9", "male", True, False, True),
    ("IV-7", "III-8", "III-9", "female", False, False, False),
]
df = pd.DataFrame(rows, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
people = df.dropna(subset=[PERSON]).reset_index(drop=True)
in_chart = set(people[PERSON])
parents_of = {
    person: tuple(p for p in (father, mother) if p in in_chart)
    for person, father, mother in people[[PERSON, FATHER, MOTHER]].itertuples(index=False)
}

# Couples follow from shared children; a parent outside the chart is ignored
partner = {}
for parents in parents_of.values():
    if len(parents) > 1:
        partner[parents[0]], partner[parents[1]] = parents[1], parents[0]

# Generations follow from descent: a child sits one row below its parents, a partner from outside joins their row
generation = dict.fromkeys(in_chart, 1)
for _ in range(len(people)):
    for person, parents in parents_of.items():
        if parents:
            generation[person] = max(generation[p] for p in parents) + 1
        elif person in partner and parents_of[partner[person]]:
            generation[person] = generation[partner[person]]
people["generation"] = people[PERSON].map(generation)
people = people.sort_values("generation", kind="stable")
people["rank"] = people.groupby("generation").cumcount() + 1

# Layout: each row in table order, sibships centred under their parents, pushed right where they would collide
x_of = {}
for _, row in people.groupby("generation", sort=True):
    desired = {}
    for (father, mother), sibs in row.groupby([FATHER, MOTHER], sort=False, dropna=False):
        parent_x = [x_of[p] for p in (father, mother) if p in x_of]
        if parent_x:
            centre = np.mean(parent_x)
            for j, child in enumerate(sibs[PERSON]):
                desired[child] = centre + j - (len(sibs) - 1) / 2
    prev_person, prev_x = None, None
    for person in row[PERSON]:
        mate = partner.get(person)
        if person in desired:
            target = desired[person]
        elif mate in x_of:
            target = x_of[mate] + 1
        elif mate in desired:
            target = desired[mate] - 1
        else:
            target = prev_x + 1 if prev_x is not None else 0
        if prev_x is not None:
            siblings = bool(parents_of[person]) and parents_of[prev_person] == parents_of[person]
            related = partner.get(prev_person) == person or siblings
            target = max(target, prev_x + (1.0 if related else 1.5))
        x_of[person] = target
        prev_person, prev_x = person, target

people["x"] = people[PERSON].map(x_of)
people["y"] = -people["generation"].astype(float)
people["marker"] = people[SEX].map(SEX_MARKERS).fillna("D")
people["fill"] = np.where(people[AFFECTED].fillna(False).astype(bool), "affected", "unaffected")
y_of = dict(zip(people[PERSON], people["y"], strict=True))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
line_style = {"color": INK_SOFT, "linewidth": 1.4, "solid_capstyle": "butt", "zorder": 1}

# Mating lines, descent lines, sibship lines and drops, all at right angles
families = people[PERSON].map(parents_of)
for parents, sibs in people[families.map(len) > 0].groupby(families, sort=False):
    parent_y = y_of[parents[0]]
    mid = np.mean([x_of[p] for p in parents])
    if len(parents) > 1:
        ax.plot([x_of[p] for p in parents], [parent_y, parent_y], **line_style)
    sibship_y = parent_y - 0.5
    ax.plot([mid, mid], [parent_y, sibship_y], **line_style)
    child_x = sibs["x"].to_numpy()
    ax.plot([min(child_x.min(), mid), max(child_x.max(), mid)], [sibship_y, sibship_y], **line_style)
    for cx, cy in zip(child_x, sibs["y"], strict=True):
        ax.plot([cx, cx], [sibship_y, cy], **line_style)

# Symbols: shape by sex, filled when affected, open when not
marker_map = {m: m for m in people["marker"].unique()}
sns.scatterplot(
    data=people,
    x="x",
    y="y",
    style="marker",
    markers=marker_map,
    hue="fill",
    palette={"affected": BRAND, "unaffected": PAGE_BG},
    size="marker",
    sizes={m: MARKER_AREA.get(m, MARKER_AREA["D"]) for m in marker_map},
    edgecolor=INK,
    linewidth=1.6,
    legend=False,
    zorder=3,
    ax=ax,
)

# Deceased: a diagonal stroke across the symbol
dead = people[people[DECEASED].fillna(False).astype(bool)]
ax.scatter(dead["x"], dead["y"], marker=(2, 2, -45), s=1400, color=INK, linewidth=1.8, zorder=4)

# Proband: one arrow pointing at the symbol from the lower left
for px, py in people.loc[people[PROBAND].fillna(False).astype(bool), ["x", "y"]].itertuples(index=False):
    ax.annotate(
        "",
        xy=(px, py),
        xytext=(-26, -22),
        textcoords="offset points",
        xycoords="data",
        arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.8, "shrinkA": 0, "shrinkB": 9, "mutation_scale": 12},
        zorder=5,
    )

# Numbers within each row under the symbols, Roman numerals at the left of each row
for rank, px, py in people[["rank", "x", "y"]].itertuples(index=False):
    ax.text(px, py - 0.2, f"{rank:.0f}", ha="center", va="top", fontsize=8, color=INK_SOFT)
left_edge = people["x"].min() - 1.1
for gen, py in people.groupby("generation", sort=True)["y"].first().items():
    numeral = ROMAN[gen - 1] if gen <= len(ROMAN) else str(gen)
    ax.text(left_edge, py, numeral, ha="right", va="center", fontsize=11, fontweight="bold", color=INK)

# Legend explains every marking in use
handles = [
    Line2D(
        [],
        [],
        marker=m,
        linestyle="",
        markersize=9 * np.sqrt(MARKER_AREA[m] / MARKER_AREA["s"]),
        markerfacecolor=PAGE_BG,
        markeredgecolor=INK,
        label=label,
    )
    for m, label in SEX_LABELS.items()
    if m in marker_map
]
handles += [
    Line2D([], [], marker="s", linestyle="", markersize=9, markerfacecolor=BRAND, markeredgecolor=INK, label=TRAIT),
    Line2D(
        [], [], marker="s", linestyle="", markersize=9, markerfacecolor=PAGE_BG, markeredgecolor=INK, label="Unaffected"
    ),
]
if not dead.empty:
    handles.append(
        Line2D([], [], marker=(2, 2, -45), linestyle="", markersize=14, color=INK, markeredgewidth=1.8, label=DECEASED)
    )
if people[PROBAND].fillna(False).astype(bool).any():
    handles.append(Line2D([], [], marker="$↗$", linestyle="", markersize=12, color=INK, label=PROBAND))
ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=True, labelcolor=INK_SOFT)

# Style
title = "Inherited Night Blindness · pedigree-genetic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1.0, 67 / len(title)))), fontweight="medium", color=INK)
ax.set_xlim(left_edge - 0.5, people["x"].max() + 0.6)
ax.set_ylim(people["y"].min() - 0.45, people["y"].max() + 0.35)
ax.set_axis_off()

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # never bbox_inches='tight': it trims the canvas
