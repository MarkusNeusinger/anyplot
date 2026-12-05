""" anyplot.ai
donut-nested: Nested Donut Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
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

# Imprint palette: all eight positions, one per parent in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 0.05  # outer segments below this share of the total are named in the legend only
TINT_STEP = 0.15  # each further child of a parent is blended this much further toward white

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: level_1
CATEGORY = "Expense category"  # role: level_2
BUDGET = "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering"] * 4 + ["Marketing"] * 3 + ["Sales"] * 3 + ["Operations"] * 2,
        CATEGORY: [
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
        BUDGET: [22, 12, 8, 3, 14, 7, 4, 10, 5, 3, 8, 4],
    }
)

# Plot: reads only df and the constants above
parents = df.groupby(DEPARTMENT, sort=False)[BUDGET].sum()
total = df[BUDGET].sum()
parent_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(parents.index)}


# Children take their parent's hue, blended further toward white for each later sibling
def tint(hex_color, amount):
    rgb = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (255 - c) * amount):02x}" for c in rgb)


child_rank = df.groupby(DEPARTMENT, sort=False).cumcount()
child_colors = [
    tint(parent_colors.get(parent, INK_SOFT), TINT_STEP * (rank + 1))
    for parent, rank in zip(df[DEPARTMENT], child_rank, strict=True)
]

# Largest parent and largest child are the focal points: bold and pulled out slightly
top_parent = parents.idxmax()
top_child = df.loc[df[BUDGET].idxmax(), CATEGORY]
inner_labels = [
    f"<b>{name}<br>{value / total:.0%}</b>" if name == top_parent else f"{name}<br>{value / total:.0%}"
    for name, value in parents.items()
]
outer_labels = [
    (f"<b>{name}</b>" if name == top_child else name) if value / total >= LABEL_MIN_SHARE else ""
    for name, value in zip(df[CATEGORY], df[BUDGET], strict=True)
]
inner_pull = [0.04 if name == top_parent else 0 for name in parents.index]
outer_pull = [0.04 if name == top_child else 0 for name in df[CATEGORY]]

fig = go.Figure()

# Inner ring - parents. Its domain sits slightly inside the outer ring's hole so a
# thin gap separates the two levels. Both traces share direction and rotation so each
# parent's children span exactly the parent's arc.
fig.add_trace(
    go.Pie(
        values=parents.values,
        labels=parents.index,
        text=inner_labels,
        hole=0.4,
        domain={"x": [0.305, 0.655], "y": [0.189, 0.811]},
        marker={"colors": [parent_colors[name] for name in parents.index], "line": {"color": PAGE_BG, "width": 3}},
        pull=inner_pull,
        textinfo="text",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont={"size": 11, "color": "white"},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name=DEPARTMENT,
        sort=False,
        direction="clockwise",
        rotation=0,
    )
)

# Outer ring - children
fig.add_trace(
    go.Pie(
        values=df[BUDGET],
        labels=df[CATEGORY],
        text=outer_labels,
        hole=0.72,
        domain={"x": [0.12, 0.84], "y": [0.05, 0.95]},
        marker={"colors": child_colors, "line": {"color": PAGE_BG, "width": 2}},
        pull=outer_pull,
        textinfo="text",
        textposition="outside",
        textfont={"size": 11, "color": INK},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name=CATEGORY,
        sort=False,
        direction="clockwise",
        rotation=0,
    )
)

# Style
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
        "x": 0.88,
        "y": 0.5,
        "yanchor": "middle",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    uniformtext={"minsize": 11, "mode": "show"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 40, "r": 50, "t": 50, "b": 40},
    annotations=[
        {
            "text": f"<b>${total}M</b><br>Total Budget",
            "x": 0.48,
            "y": 0.5,
            "font": {"size": 14, "color": INK},
            "showarrow": False,
        }
    ],
)

# Save PNG (3200 x 1800 px) and interactive HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
