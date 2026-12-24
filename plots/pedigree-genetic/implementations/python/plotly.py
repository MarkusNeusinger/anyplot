""" anyplot.ai
pedigree-genetic: Pedigree Chart for Genetic Inheritance
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-24
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one trait colour

# Constants
SYMBOLS = {"male": "square", "female": "circle", "unknown": "diamond"}
SEX_NAMES = {"male": "Male", "female": "Female", "unknown": "Unknown sex"}
FAMILY_GAP = 1.6  # spacing between neighbouring families, in symbol widths
SIBSHIP_DROP = 0.55  # depth of the sibship line below the parents' row


def to_roman(n):
    out = ""
    for value, digits in [(50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= value:
            out += digits
            n -= value
    return out


# Columns: set these to your table's column names
PERSON = "Person"  # role: person_id
FATHER = "Father"  # role: father_id
MOTHER = "Mother"  # role: mother_id
SEX = "Sex"  # role: sex
AFFECTED = "Affected: G6PD deficiency"  # role: affected
DECEASED = "Deceased"  # role: deceased
PROBAND = "Proband"  # role: proband

# Data: replace this block with your own table, for example df = pd.read_csv("pedigree.csv")
# An invented family screened before antimalarial prophylaxis; G6PD deficiency is X-linked recessive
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
    ("III-2", None, None, "female", False, False, False),
    ("III-3", None, None, "male", False, False, False),
    ("III-4", "II-1", "II-2", "female", False, False, False),
    ("III-5", "II-1", "II-2", "male", False, False, False),
    ("III-6", "II-3", "II-4", "female", False, False, False),
    ("III-7", "II-3", "II-4", "male", False, False, False),
    ("III-8", "II-5", "II-6", "male", True, False, False),
    ("III-9", "II-5", "II-6", "female", False, False, False),
    ("III-10", "II-5", "II-6", "unknown", False, True, False),
    ("IV-1", "III-1", "III-2", "female", False, False, False),
    ("IV-2", "III-1", "III-2", "male", False, False, False),
    ("IV-3", "III-3", "III-4", "male", True, False, True),
    ("IV-4", "III-3", "III-4", "female", False, False, False),
    ("IV-5", "III-3", "III-4", "male", False, False, False),
]
df = pd.DataFrame(rows, columns=[PERSON, FATHER, MOTHER, SEX, AFFECTED, DECEASED, PROBAND])

# Plot: reads only df and the constants above
people = df.copy()
people[PERSON] = people[PERSON].astype(str)
for flag in (AFFECTED, DECEASED, PROBAND):
    people[flag] = people[flag].astype("boolean").fillna(False).astype(bool)
present = set(people[PERSON])
for parent in (FATHER, MOTHER):
    people[parent] = people[parent].where(people[parent].astype(str).isin(present)).astype(object)
own_parents = {
    row[PERSON]: tuple(str(p) for p in (row[FATHER], row[MOTHER]) if pd.notna(p)) for _, row in people.iterrows()
}

# Couples follow from shared children; each knows its partners and its children
couples = {}
for pid, parents in own_parents.items():
    if parents:
        couples.setdefault(parents, []).append(pid)
partner_of = {p: parents for parents in couples if parents[1:] for p in parents}
mate_of = {pid: [p for p in partner_of.get(pid, ()) if p != pid] for pid in own_parents}

# Generations follow from the parents; a married-in partner shares the row of the partner
generation = dict.fromkeys(own_parents, 1)
for _ in range(len(own_parents)):
    for pid, parents in own_parents.items():
        if parents:
            generation[pid] = 1 + max(generation[p] for p in parents)
        else:
            generation[pid] = max([1] + [generation[m] for m in mate_of[pid] if own_parents[m]])
people["generation"] = people[PERSON].map(generation)
people = people.sort_values("generation", kind="stable").reset_index(drop=True)
people["number"] = people.groupby("generation").cumcount() + 1

# A married-in partner belongs to the family of the partner who has parents in the chart
family_of = {}
for pid, own in own_parents.items():
    mates = mate_of[pid]
    family_of[pid] = own or (own_parents[mates[0]] if mates else ()) or (pid,)

# Layout bottom-up: each couple centred over its children, families kept apart left to right
x_of = {}
for row_number in sorted(people["generation"].unique(), reverse=True):
    row = people[people["generation"] == row_number]
    previous, previous_family = None, None
    for _, person in row.iterrows():
        pid = person[PERSON]
        family = family_of[pid]
        gap = 1.0 if family == previous_family else FAMILY_GAP
        wanted = previous + gap if previous is not None else 0.0
        couple = partner_of.get(pid)
        if couple and couple in couples:
            child_x = [x_of[c] for c in couples[couple] if c in x_of]
            if child_x:
                centre = (min(child_x) + max(child_x)) / 2
                wanted = centre + (-0.5 if pid == couple[0] else 0.5)
        x = wanted if previous is None else max(wanted, previous + gap)
        x_of[pid] = x
        previous, previous_family = x, family
people["x"] = people[PERSON].map(x_of)
people["y"] = people["generation"].astype(float)

# Lines: mating line, drop to the sibship line, sibship line, drop to each child
line_x, line_y = [], []
for parents, children in couples.items():
    parent_x = [x_of[p] for p in parents]
    parent_y = float(people.loc[people[PERSON] == parents[0], "y"].iloc[0])
    centre = sum(parent_x) / len(parent_x)
    sib_y = parent_y + SIBSHIP_DROP
    child_x = [x_of[c] for c in children]
    child_y = [generation[c] for c in children]
    for left, right in zip(parent_x, parent_x[1:], strict=False):
        line_x += [left, right, None]
        line_y += [parent_y, parent_y, None]
    line_x += [centre, centre, None, min(child_x + [centre]), max(child_x + [centre]), None]
    line_y += [parent_y, sib_y, None, sib_y, sib_y, None]
    for cx, cy in zip(child_x, child_y, strict=True):
        line_x += [cx, cx, None]
        line_y += [sib_y, cy, None]

MARKER = 25
CLEAR = "rgba(0,0,0,0)"
CANVAS_W, CANVAS_H, MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 800, 450, 60, 20, 60, 30
PLOT_W, PLOT_H = CANVAS_W - MARGIN_L - MARGIN_R, CANVAS_H - MARGIN_T - MARGIN_B
TREE_SHARE = 0.69  # share of the plot width for the tree; the rest holds the legend panel
LEGEND_W = (1 - TREE_SHARE - 0.02) * PLOT_W  # legend panel width in px
fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=line_x, y=line_y, mode="lines", line=dict(color=INK_SOFT, width=2.5), hoverinfo="skip", showlegend=False
    )
)

status = people[AFFECTED].map({True: "affected", False: "unaffected"})
status = status + people[DECEASED].map({True: ", deceased", False: ""})
status = status + people[PROBAND].map({True: ", proband", False: ""})
fig.add_trace(
    go.Scatter(
        x=people["x"],
        y=people["y"],
        mode="markers+text",
        marker=dict(
            symbol=people[SEX].map(SYMBOLS).fillna("diamond"),
            size=MARKER,
            color=people[AFFECTED].map({True: BRAND, False: PAGE_BG}),
            line=dict(color=INK, width=2.5),
        ),
        text=people["number"].astype(str),
        textposition="bottom center",
        textfont=dict(size=13, color=INK_SOFT),
        customdata=pd.concat([people[PERSON], people[SEX].fillna("sex not recorded"), status], axis=1),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}, %{customdata[2]}<extra></extra>",
        showlegend=False,
    )
)

deceased = people[people[DECEASED]]
fig.add_trace(
    go.Scatter(
        x=deceased["x"],
        y=deceased["y"],
        mode="markers",
        marker=dict(symbol="line-ne", size=MARKER * 1.55, line=dict(color=INK, width=2.5)),
        hoverinfo="skip",
        showlegend=False,
    )
)

for _, proband in people[people[PROBAND]].iterrows():
    fig.add_annotation(
        x=proband["x"],
        y=proband["y"],
        ax=-42,
        ay=38,
        showarrow=True,
        arrowhead=2,
        arrowsize=1.3,
        arrowwidth=2.5,
        arrowcolor=INK,
        standoff=MARKER / 2 + 2,
        text="",
    )

# Legend: one entry for every marking the family uses
legend_entries = [
    (SEX_NAMES.get(sex, str(sex)), dict(symbol=symbol, color=PAGE_BG, line=dict(color=INK, width=2.5)))
    for sex, symbol in SYMBOLS.items()
    if (people[SEX] == sex).any()
]
if people[AFFECTED].any():
    legend_entries.append((AFFECTED, dict(symbol="square", color=BRAND, line=dict(color=INK, width=2.5))))
if people[DECEASED].any():
    legend_entries.append((DECEASED, dict(symbol="line-ne", color=INK, line=dict(color=INK, width=2.5))))
if people[PROBAND].any():
    # No marker: the proband sample is the full arrow annotation drawn below
    legend_entries.append((PROBAND, dict(symbol="circle", color=CLEAR, line=dict(color=CLEAR, width=0))))

# The legend is a pixel-scaled side panel (second axis pair), so the row pitch is fixed
legend_pitch = 36  # px per row; the samples are 18 px, so no two touch
legend_top = (PLOT_H - legend_pitch * len(legend_entries)) / 2
glyph_x = 20
fig.add_shape(
    type="rect",
    xref="x2",
    yref="y2",
    x0=0,
    x1=LEGEND_W,
    y0=legend_top - 4,
    y1=legend_top + legend_pitch * len(legend_entries) + 4,
    fillcolor=ELEVATED_BG,
    line=dict(color=INK_SOFT, width=1),
    layer="below",
)
fig.add_trace(
    go.Scatter(
        x=[glyph_x] * len(legend_entries),
        y=[legend_top + legend_pitch * (i + 0.5) for i in range(len(legend_entries))],
        xaxis="x2",
        yaxis="y2",
        mode="markers",
        marker=dict(
            size=18,
            symbol=[m["symbol"] for _, m in legend_entries],
            color=[m["color"] for _, m in legend_entries],
            line=dict(color=[m["line"]["color"] for _, m in legend_entries], width=2.5),
        ),
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=[glyph_x + 22] * len(legend_entries),
        y=[legend_top + legend_pitch * (i + 0.5) for i in range(len(legend_entries))],
        xaxis="x2",
        yaxis="y2",
        mode="text",
        text=[name for name, _ in legend_entries],
        textposition="middle right",
        textfont=dict(size=13, color=INK_SOFT),
        hoverinfo="skip",
        showlegend=False,
    )
)
if people[PROBAND].any():
    arrow_row = legend_top + legend_pitch * (len(legend_entries) - 0.5)
    fig.add_annotation(
        xref="x2",
        yref="y2",
        x=glyph_x + 12,
        y=arrow_row - 12,
        ax=-24,
        ay=24,
        showarrow=True,
        arrowhead=2,
        arrowsize=1.3,
        arrowwidth=2.5,
        arrowcolor=INK,
        text="",
    )

# Style
generations = sorted(people["generation"].unique())
title = "G6PD Deficiency (X-linked) · pedigree-genetic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=CANVAS_W,
    height=CANVAS_H,
    margin=dict(l=MARGIN_L, r=MARGIN_R, t=MARGIN_T, b=MARGIN_B),
    showlegend=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(text=title, font=dict(size=round(16 * 67 / len(title)), color=INK), x=0.5, xanchor="center"),
    xaxis=dict(visible=False, domain=[0, TREE_SHARE], range=[people["x"].min() - 0.8, people["x"].max() + 0.8]),
    xaxis2=dict(visible=False, domain=[1 - LEGEND_W / PLOT_W, 1], range=[0, LEGEND_W], anchor="y2"),
    yaxis2=dict(visible=False, domain=[0, 1], range=[PLOT_H, 0], anchor="x2"),
    yaxis=dict(
        autorange=False,
        range=[max(generations) + 0.45, min(generations) - 0.35],
        tickvals=generations,
        ticktext=[to_roman(g) for g in generations],
        tickfont=dict(size=16, color=INK),
        showgrid=False,
        zeroline=False,
        showline=False,
        ticks="",
    ),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
