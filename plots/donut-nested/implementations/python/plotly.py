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

# Imprint palette (canonical order): one position per parent category
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_THRESHOLD = 5  # outer segments below this value are named only in the legend
TINT_STEP = 0.15  # each further child blends this much more toward white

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
total = parents.sum()
parent_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(parents.index)}


def tint(hex_color, amount):
    """Blend a #rrggbb color toward white by `amount` (0 = unchanged, 1 = white)."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    r, g, b = (round(c + (255 - c) * amount) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


# Children take their parent's hue, one lighter step per sibling
child_rank = df.groupby(DEPARTMENT, sort=False).cumcount()
child_colors = [
    tint(parent_colors[dept], min(TINT_STEP * (rank + 1), 0.8))
    for dept, rank in zip(df[DEPARTMENT], child_rank, strict=True)
]

# Largest parent and largest child are the focal point: bold text and a small pull-out
top_parent = parents.idxmax()
top_child = df[BUDGET].idxmax()
inner_labels = [
    f"<b>{name}<br>{value / total:.0%}</b>" if name == top_parent else f"{name}<br>{value / total:.0%}"
    for name, value in parents.items()
]
outer_labels = [
    (f"<b>{name}</b>" if idx == top_child else name) if value >= LABEL_THRESHOLD else ""
    for idx, name, value in zip(df.index, df[CATEGORY], df[BUDGET], strict=True)
]
inner_pull = [0.04 if name == top_parent else 0 for name in parents.index]
outer_pull = [0.04 if idx == top_child else 0 for idx in df.index]

fig = go.Figure()

# Inner ring: parents. Its domain sits slightly inside the outer ring's hole
# (outer hole radius 0.58 x 0.45 of the canvas) so a thin gap separates the rings.
fig.add_trace(
    go.Pie(
        values=parents.to_list(),
        labels=parents.index.to_list(),
        text=inner_labels,
        hole=0.533,
        domain={"x": [0.3776, 0.6624], "y": [0.2468, 0.7532]},
        marker={"colors": [parent_colors[name] for name in parents.index], "line": {"color": PAGE_BG, "width": 3}},
        pull=inner_pull,
        textinfo="text",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont={"size": 11, "color": "white"},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name=DEPARTMENT,
        sort=False,
    )
)

# Outer ring: children, in parent order so each spans its parent's arc
fig.add_trace(
    go.Pie(
        values=df[BUDGET].to_list(),
        labels=df[CATEGORY].to_list(),
        text=outer_labels,
        hole=0.58,
        domain={"x": [0.16, 0.88], "y": [0.05, 0.95]},
        marker={"colors": child_colors, "line": {"color": PAGE_BG, "width": 2}},
        pull=outer_pull,
        textinfo="text",
        textposition="outside",
        textfont={"size": 11, "color": INK},
        hovertemplate="<b>%{label}</b><br>$%{value}M<br>%{percent}<extra></extra>",
        name=CATEGORY,
        sort=False,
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
        "x": 0.84,
        "y": 0.5,
        "yanchor": "middle",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 40, "r": 50, "t": 50, "b": 40},
    annotations=[
        {
            "text": f"<b>${total:g}M</b><br>Total Budget",
            "x": 0.52,
            "y": 0.5,
            "font": {"size": 16, "color": INK},
            "showarrow": False,
        }
    ],
)

# Save as PNG (3200 x 1800 px) and interactive HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
