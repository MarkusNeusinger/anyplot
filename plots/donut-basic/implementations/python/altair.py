""" anyplot.ai
donut-basic: Basic Donut Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import importlib
import os
import sys


# Drop script directory from sys.path so the `altair` package resolves, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
pd = importlib.import_module("pandas")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per segment in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {DEPARTMENT: ["Engineering", "Marketing", "Operations", "Sales", "Support"], BUDGET: [480, 210, 155, 125, 55]}
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept, budget = DEPARTMENT.translate(ESCAPE), BUDGET.translate(ESCAPE)

total = df[BUDGET].sum()
df = df.assign(Share=df[BUDGET] / total * 100)
df["Label"] = df["Share"].round(1).astype(str) + "%"
categories = list(df[DEPARTMENT])


def label_ink(fill):
    """Dark ink on light fills, white on dark ones (the higher WCAG contrast)."""
    lin = [
        (v / 255 / 12.92) if v / 255 <= 0.04045 else (((v / 255) + 0.055) / 1.055) ** 2.4
        for v in bytes.fromhex(fill[1:])
    ]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / (0.0103 + 0.05) > 1.05 / (lum + 0.05) else "#FFFFFF"


df["LabelInk"] = [label_ink(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i in range(len(df))]

theta = alt.Theta(field=budget, type="quantitative", stack=True)
order = alt.Order(field=budget, sort="descending")

arc = (
    alt.Chart(df)
    .mark_arc(innerRadius=95, outerRadius=200, stroke=PAGE_BG, strokeWidth=3)
    .encode(
        theta=theta,
        color=alt.Color(
            field=dept,
            type="nominal",
            title=DEPARTMENT,
            scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                orient="bottom", direction="horizontal", titleFontSize=12, labelFontSize=12, symbolSize=120, padding=8
            ),
        ),
        order=order,
        tooltip=[
            alt.Tooltip(dept, type="nominal", title=DEPARTMENT),
            alt.Tooltip(budget, type="quantitative", title=BUDGET),
            alt.Tooltip("Share:Q", title="Share (%)", format=".1f"),
        ],
    )
)

labels = (
    alt.Chart(df)
    .mark_text(radius=148, fontSize=14, fontWeight="bold")
    .encode(theta=theta, order=order, text=alt.Text("Label:N"), color=alt.Color("LabelInk:N", scale=None, legend=None))
)

center = (
    alt.Chart(pd.DataFrame({"line": ["Total budget", f"${total:,.0f}K"], "y": [0.08, -0.08]}))
    .mark_text(fontSize=20, fontWeight="bold", color=INK, align="center")
    .encode(y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[-1, 1])), text="line:N")
)

chart = (
    alt.layer(arc, labels, center)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "donut-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK, offset=10
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, cornerRadius=6)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
