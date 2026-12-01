"""anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import hex_to_rgb, sample_colorscale, unlabel_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for the colored cells (fields stops, per theme)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
CALLOUT_SHARE = 0.7  # the callout looks at the latest period that this share of cohorts has reached

# Columns: set these to your table's column names
COHORT = "Signup cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention rate"  # role: retention_rate
COHORT_SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohort_names = [
    "Jan 2024",
    "Feb 2024",
    "Mar 2024",
    "Apr 2024",
    "May 2024",
    "Jun 2024",
    "Jul 2024",
    "Aug 2024",
    "Sep 2024",
    "Oct 2024",
]
sizes = [1200, 1350, 980, 1100, 1450, 1280, 1050, 1380, 1150, 900]
rows = []
for i, (name, size) in enumerate(zip(cohort_names, sizes, strict=True)):
    for j in range(len(cohort_names) - i):
        if j == 0:
            rate = 100.0
        else:
            rate = np.clip(np.exp(-0.25 * j) * 100 + np.random.normal(0, 3) + i * 0.8, 5, 100)
        rows.append({COHORT: name, PERIOD: j, RETENTION: rate, COHORT_SIZE: size})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
table = df.pivot_table(index=COHORT, columns=PERIOD, values=RETENTION, sort=False)
cohort_sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
y_labels = [f"{name}  (n={cohort_sizes[name]:,})" for name in table.index]
x_labels = [f"Month {p}" for p in table.columns]
label_of_cohort = dict(zip(table.index, y_labels, strict=True))
label_of_period = dict(zip(table.columns, x_labels, strict=True))


def luminance(rgb):
    """Relative luminance (WCAG) of an (r, g, b) tuple on 0-255."""
    r, g, b = (c / 255 for c in rgb)
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(l1, l2):
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


# Cell text takes whichever of the two inks contrasts more with the cell color on the ramp
ink_light, ink_dark = "#F0EFE8", "#1A1A17"
lum_light, lum_dark = luminance(hex_to_rgb(ink_light)), luminance(hex_to_rgb(ink_dark))

hover_text = []
for cohort in table.index:
    row_hover = []
    for period in table.columns:
        val = table.loc[cohort, period]
        if np.isnan(val):
            row_hover.append("")
        else:
            row_hover.append(
                f"<b>{cohort}</b> · Month {period}<br>"
                f"Cohort size: {cohort_sizes[cohort]:,} users<br>"
                f"Retained: <b>{val:.1f}%</b>"
            )
    hover_text.append(row_hover)

fig = go.Figure(
    data=go.Heatmap(
        z=table.to_numpy(),
        x=x_labels,
        y=y_labels,
        showscale=True,
        hovertext=hover_text,
        hoverinfo="text",
        colorscale=SEQ_FIELDS,
        zmin=0,
        zmax=100,
        colorbar={
            "title": {"text": RETENTION, "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "ticksuffix": "%",
            "tickvals": [0, 20, 40, 60, 80, 100],
            "len": 0.75,
            "thickness": 15,
            "outlinewidth": 0,
        },
        xgap=3,
        ygap=3,
    )
)

for cohort, period, rate in zip(df[COHORT], df[PERIOD], df[RETENTION], strict=True):
    if np.isnan(rate):
        continue
    cell_lum = luminance(unlabel_rgb(sample_colorscale(SEQ_FIELDS, min(max(rate / 100, 0.0), 1.0))[0]))
    text_color = ink_light if contrast(cell_lum, lum_light) >= contrast(cell_lum, lum_dark) else ink_dark
    fig.add_annotation(
        x=label_of_period[period],
        y=label_of_cohort[cohort],
        text=f"<b>{rate:.0f}%</b>",
        showarrow=False,
        font={"size": 10, "color": text_color},
    )

# Storytelling: the cohort with the best retention at the latest period most cohorts have reached
reached = df.dropna(subset=[RETENTION]).groupby(PERIOD).size()
callout_period = reached[reached >= min(CALLOUT_SHARE * df[COHORT].nunique(), reached.max())].index.max()
at_period = df[df[PERIOD] == callout_period]
best = at_period.loc[at_period[RETENTION].idxmax()]

fig.add_annotation(
    xref="paper",
    yref="paper",
    x=0.72,
    y=0.10,
    text=f"★ Best Month-{callout_period} cohort<br>{best[COHORT]}: {best[RETENTION]:.0f}%",
    showarrow=False,
    font={"size": 10, "color": INK, "family": "Arial, Helvetica, sans-serif"},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    xanchor="center",
    yanchor="middle",
    opacity=0.9,
)

# Style
title = "heatmap-cohort-retention · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": PERIOD, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
    },
    yaxis={
        "title": {"text": COHORT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "autorange": "reversed",
        "linecolor": INK_SOFT,
        "showgrid": False,
    },
    margin={"l": 155, "r": 90, "t": 80, "b": 70},
)

# Save — 2400 × 2400 square canvas (heatmap)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
