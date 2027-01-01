"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — categorical positions 1–3 colour the risk categories
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — ordered rating scales and risk zones of a risk matrix
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"]
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]
# Risk levels by score (likelihood × impact): name, lowest score, highest score, flat cell colour (same in both themes)
RISK_LEVELS = [
    ("Low", 1, 4, "#009E73"),
    ("Medium", 5, 9, "#DDCC77"),
    ("High", 10, 16, "#BD8233"),
    ("Critical", 20, 25, "#AE3030"),
]
CRITICAL_FROM = 20  # cells from this score on are red, so their text turns light
CELL_INK_DARK, CELL_INK_LIGHT = "#1A1A17", "#FAF8F1"  # text on cells: the cells do not change with the theme

RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
# Likelihood and impact are ratings from 1 (lowest) to 5 (highest) — project risk register
df = pd.DataFrame(
    {
        RISK: [
            "Server Outage",
            "Budget Overrun",
            "Key Staff Loss",
            "Scope Creep",
            "Data Breach",
            "Vendor Delay",
            "Reg. Change",
            "Req. Gap",
            "Currency Risk",
            "Power Failure",
            "Supply Issue",
            "Testing Delay",
            "Legal Dispute",
            "Team Conflict",
            "Tech Debt",
        ],
        LIKELIHOOD: [2, 4, 3, 5, 2, 3, 2, 4, 3, 1, 3, 4, 1, 2, 5],
        IMPACT: [5, 4, 4, 3, 5, 3, 4, 3, 2, 3, 4, 2, 5, 2, 2],
        CATEGORY: [
            "Technical",
            "Financial",
            "Operational",
            "Operational",
            "Technical",
            "Operational",
            "Financial",
            "Technical",
            "Financial",
            "Technical",
            "Operational",
            "Technical",
            "Financial",
            "Operational",
            "Technical",
        ],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
risk_f, like_f, impact_f, cat_f = (c.translate(ESCAPE) for c in (RISK, LIKELIHOOD, IMPACT, CATEGORY))
n_like, n_impact = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)

# Background grid: one cell per likelihood × impact pair, scored by their product
grid = pd.DataFrame(
    [(li, im, li * im) for li in range(1, n_like + 1) for im in range(1, n_impact + 1)], columns=["li", "im", "score"]
)
grid["x1"], grid["x2"], grid["y1"], grid["y2"] = grid["im"] - 0.5, grid["im"] + 0.5, grid["li"] - 0.5, grid["li"] + 0.5
level_names = [f"{name} ({lo}–{hi})" for name, lo, hi, _ in RISK_LEVELS]
grid["level"] = np.select([grid["score"] <= hi for _, _, hi, _ in RISK_LEVELS], level_names, default=level_names[-1])

# Spread items that share a cell: a diagonal shift by their rank in the cell, plus a small jitter
np.random.seed(42)
cell_key = df[LIKELIHOOD].astype(str) + "|" + df[IMPACT].astype(str)
cell_counts = cell_key.map(cell_key.value_counts())
cell_idx = cell_key.groupby(cell_key).cumcount()
shift = np.where(cell_counts > 1, cell_idx - (cell_counts - 1) / 2, 0)
items = df.assign(
    px=df[IMPACT] + shift * 0.3 + np.random.uniform(-0.04, 0.04, len(df)),
    py=df[LIKELIHOOD] + shift * 0.2 - np.where(cell_counts > 1, 0.08, 0) + np.random.uniform(-0.04, 0.04, len(df)),
)
# Labels sit below the marker, clear of the corner score; the upper item of a shared cell labels above
# Labels of a shared cell stay near the cell centre, so the long names fit inside the cell
items["label_x"] = df[IMPACT] + shift * 0.1
items["label_y"] = items["py"] + np.where(shift > 0, 0.19, -0.19)
items["score"] = df[LIKELIHOOD] * df[IMPACT]

# Score watermarks sit in the top-left corner of each cell, clear of the markers
grid["tx"], grid["ty"] = grid["x1"] + 0.06, grid["y2"] - 0.06

# Colour scales
level_scale = alt.Scale(domain=level_names, range=[c for *_, c in RISK_LEVELS])
categories = list(dict.fromkeys(df[CATEGORY]))
category_scale = alt.Scale(domain=categories, range=IMPRINT_PALETTE[: len(categories)])

# Axis labels: map the numeric ratings to their descriptive terms
x_label_expr = " : ".join(f"datum.value === {i + 1} ? '{lbl}'" for i, lbl in enumerate(IMPACT_LEVELS)) + " : ''"
y_label_expr = " : ".join(f"datum.value === {i + 1} ? '{lbl}'" for i, lbl in enumerate(LIKELIHOOD_LEVELS)) + " : ''"
legend_style = {
    "titleFontSize": 13,
    "titleFontWeight": "bold",
    "labelFontSize": 12,
    "symbolSize": 180,
    "orient": "bottom",
    "direction": "vertical",
    "fillColor": ELEVATED_BG,
    "strokeColor": INK_SOFT,
    "padding": 7,
    "cornerRadius": 5,
    "titleColor": INK,
    "labelColor": INK_SOFT,
}
cell_ink = alt.condition(alt.datum.score >= CRITICAL_FROM, alt.value(CELL_INK_LIGHT), alt.value(CELL_INK_DARK))
axis_style = {
    "labelFontSize": 12,
    "titleFontSize": 14,
    "titleFontWeight": "bold",
    "domainWidth": 0,
    "tickWidth": 0,
    "titlePadding": 12,
    "labelPadding": 8,
    "labelColor": INK_SOFT,
    "titleColor": INK,
}
x_axis = alt.Axis(values=list(range(1, n_impact + 1)), labelExpr=x_label_expr, labelAngle=0, **axis_style)
y_axis = alt.Axis(values=list(range(1, n_like + 1)), labelExpr=y_label_expr, **axis_style)
x_scale = alt.Scale(domain=[0.5, n_impact + 0.5])
y_scale = alt.Scale(domain=[0.5, n_like + 0.5])

# Layer 1: heatmap cells, delineated by a page-coloured gap
heatmap = (
    alt.Chart(grid)
    .mark_rect(stroke=PAGE_BG, strokeWidth=3, cornerRadius=4)
    .encode(
        x=alt.X("x1:Q", scale=x_scale, axis=None),
        x2="x2:Q",
        y=alt.Y("y1:Q", scale=y_scale, axis=None),
        y2="y2:Q",
        color=alt.Color(
            "level:N", scale=level_scale, legend=alt.Legend(title="Risk level", symbolType="square", **legend_style)
        ),
    )
)

# Layer 2: risk score watermark in each cell
score_text = (
    alt.Chart(grid)
    .mark_text(fontSize=12, fontWeight="bold", align="left", baseline="top", opacity=0.85)
    .encode(
        x=alt.X("tx:Q", scale=x_scale, axis=None),
        y=alt.Y("ty:Q", scale=y_scale, axis=None),
        text=alt.Text("score:Q"),
        color=cell_ink,
    )
)

# Layer 3: risk item markers coloured by category, outlined in the cell ink
markers = (
    alt.Chart(items)
    .mark_circle(size=200, strokeWidth=3, opacity=1)
    .encode(
        x=alt.X("px:Q", scale=x_scale, title=IMPACT, axis=x_axis),
        y=alt.Y("py:Q", scale=y_scale, title=LIKELIHOOD, axis=y_axis),
        color=alt.Color(cat_f, type="nominal", scale=category_scale, legend=alt.Legend(title=CATEGORY, **legend_style)),
        # the outline contrasts with every flat cell colour: dark on green, yellow and orange, light on red
        stroke=alt.condition(alt.datum.score >= CRITICAL_FROM, alt.value(CELL_INK_LIGHT), alt.value(CELL_INK_DARK)),
        tooltip=[
            alt.Tooltip(risk_f, type="nominal", title=RISK),
            alt.Tooltip(cat_f, type="nominal", title=CATEGORY),
            alt.Tooltip(like_f, type="quantitative", title=LIKELIHOOD),
            alt.Tooltip(impact_f, type="quantitative", title=IMPACT),
        ],
    )
)

# Layer 4: risk item labels
labels = (
    alt.Chart(items)
    .mark_text(fontSize=11, align="center", baseline="middle")
    .encode(
        x=alt.X("label_x:Q", scale=x_scale, axis=None),
        y=alt.Y("label_y:Q", scale=y_scale, axis=None),
        text=alt.Text(risk_f, type="nominal"),
        # cells keep their colours in both themes, so label ink depends on the cell, not the theme
        color=cell_ink,
    )
)

# Compose: square canvas, the whole chart fitted into 600 × 600 → 2400 × 2400
chart = (
    alt.layer(heatmap, score_text, markers, labels)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "heatmap-risk-matrix · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="bold",
            anchor="middle",
            color=INK,
            subtitle=f"Project risk assessment — {len(df)} risks plotted by likelihood and impact severity",
            subtitleFontSize=13,
            subtitleColor=INK_SOFT,
            subtitlePadding=8,
        ),
    )
    .resolve_axis(x="independent", y="independent")
    .resolve_scale(color="independent")
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(labelColor=INK_SOFT, titleColor=INK, domainColor=INK_SOFT, tickColor=INK_SOFT, gridOpacity=0)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save: PNG fitted to the square target, then the interactive HTML
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
