""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STAR_LEVELS = [(0.001, "***"), (0.01, "**"), (0.05, "*")]  # P ≤ threshold → label


def stars(p):
    """Significance stars for a corrected p-value, ns when none applies."""
    return next((label for threshold, label in STAR_LEVELS if p <= threshold), "ns")


# Columns: set these to your table's column names
STORAGE = "Storage regime"  # role: group
FIRMNESS = "Apple flesh firmness (N)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("firmness.csv")
np.random.seed(42)
regimes = {
    "Regular cold air": (52.0, 5.5),
    "Controlled atmosphere": (60.5, 5.0),
    "Dynamic CA": (64.0, 4.8),
    "CA + 1-MCP": (66.5, 4.5),
}
fruit_per_regime = 18
df = pd.DataFrame(
    {
        STORAGE: np.repeat(list(regimes), fruit_per_regime),
        FIRMNESS: np.concatenate(
            [np.random.normal(mean, sd, fruit_per_regime).round(1) for mean, sd in regimes.values()]
        ),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
clean = df.dropna(subset=[STORAGE, FIRMNESS])
groups = list(clean[STORAGE].drop_duplicates())
position = {g: i for i, g in enumerate(groups)}
plot_df = clean.assign(_pos=clean[STORAGE].map(position))
samples = [clean.loc[clean[STORAGE] == g, FIRMNESS].to_numpy(dtype=float) for g in groups]

# Pairwise t tests with the SD pooled over all groups, BH-corrected over every tested pair
pairs = list(combinations(range(len(groups)), 2))
dof = sum(len(s) for s in samples) - len(samples)
mse = sum(((s - s.mean()) ** 2).sum() for s in samples) / dof
raw_p = [
    2
    * stats.t.sf(
        abs(samples[i].mean() - samples[j].mean()) / np.sqrt(mse * (1 / len(samples[i]) + 1 / len(samples[j]))), dof
    )
    for i, j in pairs
]
adj_p = stats.false_discovery_control(raw_p, method="bh") if pairs else []

# Highest mark of each group (whisker end or outlier), so brackets clear everything below them
group_top = [s.max() for s in samples]
lo, hi = clean[FIRMNESS].min(), clean[FIRMNESS].max()
span = hi - lo
gap = 0.11 * span  # room for one label between stacked brackets
tick = 0.025 * span

# Stack brackets: shortest first, each one level above every mark and bracket under its span
brackets = []
for (i, j), p in sorted(zip(pairs, adj_p, strict=True), key=lambda item: item[0][1] - item[0][0]):
    under = [group_top[k] for k in range(i, j + 1)]
    under += [b["y"] for b in brackets if b["x"] <= j and b["x2"] >= i]
    brackets.append(
        {
            "x": i,
            "x2": j,
            "mid": (i + j) / 2,
            "y": max(under) + gap,
            "ybase": max(under) + gap - tick,
            "label": stars(p),
        }
    )
bracket_df = pd.DataFrame(brackets, columns=["x", "x2", "mid", "y", "ybase", "label"])
ends = pd.concat([bracket_df.assign(end=bracket_df["x"]), bracket_df.assign(end=bracket_df["x2"])])
y_top = (bracket_df["y"].max() if len(bracket_df) else hi) + 0.09 * span

x_scale = alt.Scale(domain=[-0.6, len(groups) - 0.4], nice=False, zero=False)
y_scale = alt.Scale(domain=[lo - 0.05 * span, y_top], nice=False, zero=False)
x_axis = alt.Axis(
    values=list(range(len(groups))),
    labelExpr=f"{[str(g) for g in groups]!r}[datum.value]",
    grid=False,
    ticks=False,
    labelFontSize=13,
    labelPadding=8,
)

boxes = (
    alt.Chart(plot_df)
    .mark_boxplot(
        extent=1.5,
        size=110,
        orient="vertical",
        opacity=0.9,
        box=alt.MarkConfig(stroke=INK_SOFT, strokeWidth=1.2),
        median=alt.MarkConfig(stroke=INK, strokeWidth=3),
        rule=alt.MarkConfig(stroke=INK_SOFT, strokeWidth=2),
        ticks=alt.MarkConfig(stroke=INK_SOFT, strokeWidth=2, size=40),
        outliers=alt.MarkConfig(size=110, filled=True, stroke=INK_SOFT, strokeWidth=1),
    )
    .encode(
        x=alt.X("_pos", type="quantitative", title=STORAGE, scale=x_scale, axis=x_axis),
        y=alt.Y(FIRMNESS.translate(ESCAPE), type="quantitative", title=FIRMNESS, scale=y_scale),
        color=alt.Color(
            STORAGE.translate(ESCAPE), type="nominal", sort=groups, scale=alt.Scale(range=IMPRINT_PALETTE), legend=None
        ),
    )
)

bracket_lines = alt.Chart(bracket_df).mark_rule(color=INK, strokeWidth=2).encode(x="x:Q", x2="x2", y="y:Q")
bracket_ticks = alt.Chart(ends).mark_rule(color=INK, strokeWidth=2).encode(x="end:Q", y="ybase:Q", y2="y")
bracket_labels = (
    alt.Chart(bracket_df)
    .mark_text(color=INK, fontSize=16, fontWeight="bold", baseline="bottom", dy=-3)
    .encode(x="mid:Q", y="y:Q", text="label:N")
)

title = "box-significance-brackets · python · altair · anyplot.ai"
caption = (
    f"Pairwise t tests (SD pooled over all groups), Benjamini-Hochberg corrected over all {len(pairs)} pairs  ·  "
    "* P ≤ 0.05   ** P ≤ 0.01   *** P ≤ 0.001   ns not significant"
)

chart = (
    alt.layer(boxes, bracket_lines, bracket_ticks, bracket_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle=caption,
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
            anchor="start",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=13,
        titleFontSize=14,
        titleFontWeight="normal",
    )
    .configure_axisY(ticks=False, domain=False)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
