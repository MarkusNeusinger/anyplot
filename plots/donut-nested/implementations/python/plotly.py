"""anyplot.ai
donut-nested: Nested Donut Chart
Library: plotly 6.9.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order; parents take the first positions)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
OUTER_LABEL_THRESHOLD = 5  # outer segments below this value are named only in the legend
TINT_STEP = 0.15  # each further child blends this much more toward white

# Columns: set these to your table's column names
LEVEL_1 = "Department"  # role: level_1
LEVEL_2 = "Expense category"  # role: level_2
VALUE = "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Company budget allocation: departments (inner ring) and their expense categories (outer ring)
df = pd.DataFrame(
    {
        LEVEL_1: ["Engineering"] * 4 + ["Marketing"] * 3 + ["Sales"] * 3 + ["Operations"] * 2,
        LEVEL_2: [
            "Salaries",
            "Infrastructure",
            "R&D",
            "Tools",
            "Advertising",
            "Events",
            "Content",
            "Commissions",
            "Travel",
            "Training",
            "Facilities",
            "IT Support",
        ],
        VALUE: [22, 12, 8, 3, 14, 7, 4, 10, 5, 3, 8, 4],
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[LEVEL_1, LEVEL_2, VALUE]).reset_index(drop=True)
parents = df.groupby(LEVEL_1, sort=False)[VALUE].sum()
total = parents.sum()
parent_color = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(parents.index)}


def tint(hex_color, amount):
    """Blend a hex color toward white by `amount` (0 = unchanged, 1 = white)."""
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02x}" for c in rgb)


# Children are progressively lighter tints of their parent's hue (color family per department)
df["child_rank"] = df.groupby(LEVEL_1, sort=False).cumcount()
child_colors = [
    tint(parent_color[p], min(TINT_STEP * (rank + 1), 0.85))
    for p, rank in zip(df[LEVEL_1], df["child_rank"], strict=True)
]

# Only label outer segments large enough to hold text; the rest rely on the legend.
# The largest child and the largest parent are bolded as the focal points.
top_child = df[VALUE].idxmax()
outer_labels = [
    (f"<b>{name}</b>" if i == top_child else name) if value >= OUTER_LABEL_THRESHOLD else ""
    for i, (name, value) in enumerate(zip(df[LEVEL_2], df[VALUE], strict=True))
]
top_parent = parents.idxmax()
inner_labels = [
    f"<b>{name}<br>{value / total:.0%}</b>" if name == top_parent else f"{name}<br>{value / total:.0%}"
    for name, value in parents.items()
]

# Pull the largest parent and child slightly outward as a focal-point cue
inner_pull = [0.04 if name == top_parent else 0 for name in parents.index]
outer_pull = [0.04 if i == top_child else 0 for i in range(len(df))]

# Two pie traces (inner and outer rings) with the same start angle and direction,
# so each parent's children span exactly that parent's arc
fig = go.Figure()

# Inner ring: parents. Its domain sits slightly inside the outer ring's hole so a thin gap
# separates the two levels.
fig.add_trace(
    go.Pie(
        values=parents.values,
        labels=parents.index,
        text=inner_labels,
        hole=0.3,
        domain={"x": [0.3176, 0.6024], "y": [0.2468, 0.7532]},
        marker={"colors": [parent_color[p] for p in parents.index], "line": {"color": PAGE_BG, "width": 3}},
        pull=inner_pull,
        textinfo="text",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont={"size": 11, "color": "white"},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name="Departments",
        sort=False,
        rotation=0,
        direction="clockwise",
    )
)

# Outer ring: children
fig.add_trace(
    go.Pie(
        values=df[VALUE],
        labels=df[LEVEL_2],
        text=outer_labels,
        hole=0.58,
        domain={"x": [0.10, 0.82], "y": [0.05, 0.95]},
        marker={"colors": child_colors, "line": {"color": PAGE_BG, "width": 2}},
        pull=outer_pull,
        textinfo="text",
        textposition="outside",
        textfont={"size": 11, "color": INK},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name="Categories",
        sort=False,
        rotation=0,
        direction="clockwise",
    )
)

# Layout with theme-adaptive colors
fig.update_layout(
    autosize=False,
    title={
        "text": "Company Budget Allocation · donut-nested · python · plotly · anyplot.ai",
        "font": {"size": 15, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    showlegend=True,
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "orientation": "v",
        "x": 0.87,
        "y": 0.5,
        "yanchor": "middle",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    uniformtext={"minsize": 11, "mode": "show"},
    margin={"l": 40, "r": 50, "t": 50, "b": 40},
    annotations=[
        {
            "text": f"<b>${total}M</b><br>Total<br>Budget",
            "x": 0.46,
            "y": 0.5,
            "font": {"size": 11, "color": INK},
            "showarrow": False,
        }
    ],
)

# Save as PNG (3200 x 1800 px)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)

# Save interactive HTML
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
