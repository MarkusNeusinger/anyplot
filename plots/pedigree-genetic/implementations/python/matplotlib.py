""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.path import Path
from sklearn.isotonic import isotonic_regression


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one trait colours every affected symbol

# Constants
SHAPES = {"male": "s", "female": "o", "unknown": "D"}  # standard pedigree notation
SIZE_SCALE = {"male": 1.0, "female": 1.0, "unknown": 0.75}  # a diamond reads as large as a square at 3/4 area
SEX_NAMES = {"male": "Male", "female": "Female", "unknown": "Sex unknown"}
SLASH = Path([(-1.0, -1.0), (1.0, 1.0)], [Path.MOVETO, Path.LINETO])  # deceased stroke
KIN_GAP = 1.0  # spacing between partners and between siblings
FAMILY_GAP = 1.5  # spacing between people of different families in one row


def roman(n):
    """Roman numeral of a positive integer."""
    out = ""
    for value, digits in [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        out += digits * (n // value)
        n %= value
    return out


# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Affected (red-green deficiency)"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("family.csv")
# An invented family with X-linked recessive red-green colour vision deficiency
rows = [
    ("I-1", None, None, "male", True, True, False),
    ("I-2", None, None, "female", False, True, False),
    ("II-1", None, None, "male", False, True, False),
    ("II-2", "I-1", "I-2", "female", False, False, False),
    ("II-3", "I-1", "I-2", "male", False, False, False),
    ("II-4", None, None, "female", False, False, False),
    ("II-5", None, None, "male", False, False, False),
    ("II-6", "I-1", "I-2", "female", False, False, False),
    ("III-1", "II-1", "II-2", "male", True, False, False),
    ("III-2", None, None, "male", False, False, False),
    ("III-3", "II-1", "II-2", "female", False, False, False),
    ("III-4", "II-1", "II-2", "male", False, False, False),
    ("III-5", "II-3", "II-4", "female", False, False, False),
    ("III-6", "II-3", "II-4", "male", False, False, False),
    ("III-7", "II-5", "II-6", "male", False, False, False),
    ("III-8", "II-5", "II-6", "male", True, False, False),
    ("III-9", "II-5", "II-6", "female", False, False, False),
    ("IV-1", "III-2", "III-3", "male", True, False, True),
    ("IV-2", "III-2", "III-3", "female", False, False, False),
    ("IV-3", "III-2", "III-3", "male", False, False, False),
]
df = pd.DataFrame(rows, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
people = df.dropna(subset=[PERSON]).drop_duplicates(PERSON).copy()
people[PERSON] = people[PERSON].astype(str)
people[SEX] = people[SEX].astype("string").str.lower().where(lambda s: s.isin(SHAPES), "unknown").fillna("unknown")
for flag in (AFFECTED, DECEASED, PROBAND):
    people[flag] = people[flag].astype("boolean").fillna(False).astype(bool)
known = set(people[PERSON])

# Families: the parents present in the chart, with their children in data order
families = {}
for child, father, mother in zip(people[PERSON], people[FATHER], people[MOTHER], strict=True):
    key = tuple(str(p) for p in (father, mother) if pd.notna(p) and str(p) in known and str(p) != child)
    if key:
        families.setdefault(key, []).append(child)

# Generation: children sit one row below their parents, partners share a row
depth = dict.fromkeys(people[PERSON], 0)
for _ in range(len(people)):
    for key, kids in families.items():
        level = max(depth[p] for p in key)
        for p in key:
            depth[p] = level
        for kid in kids:
            depth[kid] = max(depth[kid], level + 1)
people["row"] = people[PERSON].map(depth)
people["number"] = pd.to_numeric(people[PERSON].str.split("-").str[-1], errors="coerce")
people = people.sort_values(["row", "number"], kind="stable").reset_index(drop=True)

# Row layout: couples centred over their children and sibships under their parents,
# each row kept in ID order with at least the kin or family gap between neighbours
sibling_of = {kid: key for key, kids in families.items() for kid in kids}
partners = {frozenset(key) for key in families}
row_order = [list(group[PERSON]) for _, group in people.groupby("row", sort=True)]
x = {p: float(i) for order in row_order for i, p in enumerate(order)}
for _ in range(80):
    for key, kids in families.items():
        centre = np.mean([x[k] for k in kids])
        ends = sorted(key, key=x.get)
        half = KIN_GAP / 2 * (len(ends) - 1)  # a single parent sits straight above the sibship
        x[ends[0]], x[ends[-1]] = centre - half, centre + half
    for key, kids in families.items():
        shift = np.mean([x[p] for p in key]) - np.mean([x[k] for k in kids])
        for kid in kids:
            x[kid] += shift
    for order in row_order:
        gaps = [0.0] + [
            KIN_GAP if frozenset((a, b)) in partners or sibling_of.get(a, a) == sibling_of.get(b, b) else FAMILY_GAP
            for a, b in zip(order[:-1], order[1:], strict=True)
        ]
        offset = np.cumsum(gaps)
        fitted = isotonic_regression(np.array([x[p] for p in order]) - offset) + offset
        x.update(zip(order, fitted, strict=True))
people["x"] = people[PERSON].map(x)
people["y"] = -people["row"].astype(float)
pos = people.set_index(PERSON)[["x", "y"]]

# Connecting lines: mating line, drop to the sibship line, short drop to each child
segments = []
for key, kids in families.items():
    xs, y_par = pos.loc[list(key), "x"], pos.loc[key[0], "y"]
    mid = xs.mean()
    segments.append([(xs.min(), y_par), (xs.max(), y_par)])
    kid_x = pos.loc[kids, "x"]
    y_sib = y_par - 0.5
    segments.append([(mid, y_par), (mid, y_sib)])
    segments.append([(min(kid_x.min(), mid), y_sib), (max(kid_x.max(), mid), y_sib)])
    segments.extend([(kx, y_sib), (kx, y_sib - 0.5)] for kx in kid_x)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.add_collection(LineCollection(segments, colors=INK_SOFT, linewidths=1.6, zorder=1, capstyle="projecting"))

symbol_size = 330
for sex, group in people.groupby(SEX, sort=False):
    ax.scatter(
        group["x"],
        group["y"],
        s=symbol_size * SIZE_SCALE[sex],
        marker=SHAPES[sex],
        c=np.where(group[AFFECTED], BRAND, PAGE_BG),
        edgecolors=INK,
        linewidths=1.6,
        zorder=3,
    )

dead = people[people[DECEASED]]
ax.scatter(dead["x"], dead["y"], s=symbol_size * 1.6, marker=SLASH, c=INK, linewidths=1.6, zorder=4)

for _, person in people.iterrows():
    ax.annotate(
        str(person[PERSON]).split("-")[-1],
        (person["x"], person["y"]),
        xytext=(0, -15),
        textcoords="offset points",
        ha="center",
        va="top",
        fontsize=8,
        color=INK_SOFT,
    )

for _, person in people[people[PROBAND]].iterrows():
    ax.annotate(
        "",
        xy=(person["x"], person["y"]),
        xytext=(-26, -20),
        textcoords="offset points",
        arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.8, "shrinkA": 0, "shrinkB": 8, "mutation_scale": 14},
        zorder=5,
    )

# Legend: one entry per marking in use
open_kw = {"linestyle": "none", "markersize": 11, "markerfacecolor": PAGE_BG, "markeredgecolor": INK, "mew": 1.4}
handles, labels, handler_map = [], [], {tuple: HandlerTuple(ndivide=None, pad=0.6)}
sexes_drawn = set(people[SEX])
for sex, name in SEX_NAMES.items():
    if sex in sexes_drawn:
        handles.append(Line2D([], [], marker=SHAPES[sex], **open_kw))
        labels.append(name)
if people[AFFECTED].any():
    filled_kw = {**open_kw, "markerfacecolor": BRAND}
    handles.append((Line2D([], [], marker="s", **filled_kw), Line2D([], [], marker="o", **filled_kw)))
    labels.append(AFFECTED)
if people[DECEASED].any():
    deceased_handle = (
        Line2D([], [], marker="s", **open_kw),
        Line2D([], [], marker=SLASH, linestyle="none", markersize=14, markeredgecolor=INK, mew=1.4),
    )
    handler_map[deceased_handle] = HandlerTuple(ndivide=1)  # slash drawn through the square, as in the chart
    handles.append(deceased_handle)
    labels.append(DECEASED)
if people[PROBAND].any():
    handles.append(Line2D([], [], marker=r"$\nearrow$", linestyle="none", markersize=11, color=INK))
    labels.append(PROBAND)
leg = ax.legend(
    handles,
    labels,
    handler_map=handler_map,
    loc="lower right",
    ncols=2,
    fontsize=8,
    frameon=True,
    borderpad=0.8,
    labelspacing=0.8,
    columnspacing=1.6,
    handlelength=2.6,
    handletextpad=1.2,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Style
title = "Colour Vision Deficiency · pedigree-genetic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=12)
rows_drawn = np.sort(people["row"].unique())
ax.set_yticks(-rows_drawn.astype(float), [roman(int(r) + 1) for r in rows_drawn])
ax.tick_params(axis="y", length=0, labelsize=11, colors=INK, pad=14)
ax.set_xticks([])
ax.set_ylabel("Generation", fontsize=10, color=INK, labelpad=10)
for side in ax.spines.values():
    side.set_visible(False)
ax.set_xlim(people["x"].min() - 0.8, people["x"].max() + 0.8)
ax.set_ylim(people["y"].min() - 0.45, people["y"].max() + 0.35)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
