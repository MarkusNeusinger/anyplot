""" anyplot.ai
sunburst-basic: Basic Sunburst Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Off-black / off-white text tokens for on-segment labels — never pure #000/#FFF
DARK_TEXT = "#1A1A17"
LIGHT_TEXT = "#F0EFE8"

# Imprint palette — canonical order, first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
LEVEL_1 = "Company"  # role: level_1
LEVEL_2 = "Department"  # role: level_2
LEVEL_3 = "Team"  # role: level_3
VALUE = "Budget ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# One row per leaf: company budget by department and team, in $M
df = pd.DataFrame(
    {
        LEVEL_1: ["Company"] * 10,
        LEVEL_2: ["Engineering"] * 3 + ["Sales"] * 2 + ["Marketing"] * 3 + ["Operations"] * 2,
        LEVEL_3: ["Backend", "Frontend", "DevOps", "Enterprise", "SMB", "Digital", "Brand", "Events", "HR", "Finance"],
        VALUE: [8, 6, 4, 10, 5, 4, 3, 2, 3, 5],
    }
)

# Plot: reads only df and the constants above
# Nodes of the three rings: root, departments (sums of their teams), teams
root_rows = df.groupby(LEVEL_1, sort=False)[VALUE].sum()
dept_rows = df.groupby([LEVEL_1, LEVEL_2], sort=False)[VALUE].sum()
total = df[VALUE].sum()


def blend(hex_color, amount):
    """Mix a color toward white (amount > 0) or toward black (amount < 0)."""
    target = 255 if amount > 0 else 0
    rgb = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02X}" for c in rgb)


def on_segment_text_color(hex_color):
    """WCAG relative luminance -> pick the off-black or off-white text token."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    # 0.18 is where the two text tokens give equal contrast on the fill
    return DARK_TEXT if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.18 else LIGHT_TEXT


def blend_with_page(hex_color, opacity=0.88):
    """The color as seen at the given opacity over the page background."""
    fg = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    bg = [int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(f * opacity + b * (1 - opacity)):02X}" for f, b in zip(fg, bg, strict=True))


labels, parents, values, colors = [], [], [], []
for root, root_value in root_rows.items():
    labels.append(root)
    parents.append("")
    values.append(root_value)
    colors.append(ELEVATED_BG)

dept_color = {}
for i, ((root, dept), dept_value) in enumerate(dept_rows.items()):
    dept_color[dept] = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    labels.append(dept)
    parents.append(root)
    values.append(dept_value)
    colors.append(dept_color[dept])

# Teams carry their department's hue as lighter / base / darker shades
for dept, teams in df.groupby(LEVEL_2, sort=False):
    shades = [0.0] if len(teams) == 1 else [0.3 - 0.5 * k / (len(teams) - 1) for k in range(len(teams))]
    for (_, row), shade in zip(teams.iterrows(), shades, strict=True):
        labels.append(row[LEVEL_3])
        parents.append(dept)
        values.append(row[VALUE])
        colors.append(blend(dept_color[dept], shade) if shade else dept_color[dept])

# Per-segment text color keeps every label legible without relying on Plotly's auto-contrast
# Leaves are drawn at 0.88 opacity, so judge them on the fill the reader sees: the color mixed with the page
text_colors = [
    on_segment_text_color(blend_with_page(c) if label in df[LEVEL_3].values else c)
    for label, c in zip(labels, colors, strict=True)
]

fig = go.Figure(
    go.Sunburst(
        labels=labels,
        parents=parents,
        values=values,
        branchvalues="total",
        marker={"colors": colors, "line": {"color": PAGE_BG, "width": 2}},
        textfont={"size": 13, "color": text_colors},
        insidetextorientation="radial",
        hovertemplate=f"<b>%{{label}}</b><br>{VALUE}: %{{value}}<br>%{{percentParent:.1%}} of %{{parent}}<extra></extra>",
        leaf={"opacity": 0.88},
    )
)

fig.update_layout(
    title={
        "text": "sunburst-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"t": 60, "l": 40, "r": 40, "b": 40},
)

# Square format — optimal for symmetric radial charts (2400x2400 via width=600 height=600 scale=4)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
