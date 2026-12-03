"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# "Other" is a semantic rest/remainder bucket — use the theme-adaptive muted anchor, not the next ordinal hue
ANYPLOT_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"


def _srgb_channel(c):
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def contrast_text_color(bg_hex):
    """Pick white or ink label text — whichever clears WCAG contrast against bg_hex."""
    r, g, b = (int(bg_hex.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4))
    lum = 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)
    contrast_white = 1.05 / (lum + 0.05)
    contrast_ink = (lum + 0.05) / 0.06  # ink (#1A1A17) luminance ≈ 0.01
    return "#FFFFFF" if contrast_white >= contrast_ink else "#1A1A17"


# Constants
SEMANTIC_COLORS = {"Other": ANYPLOT_MUTED}  # remainder bucket: muted anchor, looked up with a palette fallback
LABEL_MIN_SHARE = 6  # segments thinner than this share (%) stay unlabeled

# Columns: set these to your table's column names
REGION = "Region"  # role: category
OS = "Operating system"  # role: component
SHIPMENTS = "Shipments (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("shipments.csv")
# Raw device shipments by OS and region, ordered ascending by iOS share so the bars read
# left-to-right as a rising narrative. Totals differ per region; shares are normalized below.
raw_shipments = {
    "Africa": {"iOS": 4, "Android": 44, "Other": 2},
    "Asia": {"iOS": 45, "Android": 249, "Other": 6},
    "South America": {"iOS": 27, "Android": 117, "Other": 6},
    "Europe": {"iOS": 64, "Android": 130, "Other": 6},
    "North America": {"iOS": 208, "Android": 180, "Other": 12},
}
df = pd.DataFrame(
    [
        {REGION: region, OS: system, SHIPMENTS: units}
        for region, by_system in raw_shipments.items()
        for system, units in by_system.items()
    ]
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=REGION, columns=OS, values=SHIPMENTS, aggfunc="sum", sort=False)
shares = table.div(table.sum(axis=1), axis=0) * 100
lead_share = shares.idxmax(axis=1)
first_region, last_region = shares.index[0], shares.index[-1]
first_component = shares.columns[0]
subtitle = (
    f"{lead_share.mode()[0]} leads {'every region' if lead_share.nunique() == 1 else 'most regions'}"
    f" \u2014 {first_component} share climbs from {shares.loc[first_region, first_component]:.0f}% in {first_region}"
    f" to {shares.loc[last_region, first_component]:.0f}% in {last_region}"
)

fig = go.Figure()

for i, component in enumerate(shares.columns):
    values = shares[component]
    color = SEMANTIC_COLORS.get(component, IMPRINT_PALETTE[i])
    fig.add_trace(
        go.Bar(
            name=component,
            x=list(shares.index),
            y=list(values),
            marker=dict(color=color, line=dict(color=PAGE_BG, width=2)),
            text=[f"{v:.0f}%" if pd.notna(v) and v >= LABEL_MIN_SHARE else "" for v in values],
            textposition="inside",
            insidetextanchor="middle",
            textfont=dict(size=13, color=contrast_text_color(color)),
            hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y:.0f}%<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    barmode="stack",
    bargap=0.25,
    title=dict(
        text="bar-stacked-percent · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        subtitle=dict(text=subtitle, font=dict(size=11, color=INK_SOFT)),
        x=0.5,
        xanchor="center",
    ),
    xaxis=dict(
        title=dict(text=REGION, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=False,
        showline=True,
        linecolor=INK_SOFT,
        linewidth=1.5,
    ),
    yaxis=dict(
        title=dict(text="Market Share (%)", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[0, 100],
        ticksuffix="%",
        showgrid=True,
        gridcolor=GRID,
        showline=True,
        linecolor=INK_SOFT,
        linewidth=1.5,
    ),
    legend=dict(
        orientation="h",
        yanchor="top",
        y=-0.2,
        xanchor="center",
        x=0.5,
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        borderwidth=0,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=90, r=40, t=110, b=110),
    hovermode="x unified",
)

# Save — hard target 3200×1800 (landscape), see prompts/library/plotly.md "Canvas"
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
