"""anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor — outside the categorical pool

# Imprint sequential ramp for filled cells (fields stops, per theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
FACTOR_ROW = "Factor"  # label of the extra row under the triangle that holds the development factors
TEXT_DARK = "#1A1A17"  # cell text on light fills
TEXT_LIGHT = "#FAF8F1"  # cell text on dark fills


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def text_on(fill_hex):
    """Cell text color with the higher contrast against the fill (WCAG relative luminance)."""
    if not fill_hex.startswith("#"):
        return TEXT_DARK  # a missing value draws no fill
    lin = [
        ((c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4)
        for c in (int(fill_hex[i : i + 2], 16) for i in (1, 3, 5))
    ]
    luminance = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return TEXT_DARK if luminance > 0.179 else TEXT_LIGHT


# Columns: set these to your table's column names
ACCIDENT_YEAR = "Accident / Origin Year"  # role: accident_year
DEV_PERIOD = "Development Period (Years)"  # role: development_period
CUMULATIVE = "Cumulative Claims ($)"  # role: cumulative_amount
IS_PROJECTED = "Is projected"  # role: is_projected
DEV_FACTOR = "Age-to-Age Factor"  # role: development_factor

# Data: replace this block with your own table, for example df = pd.read_csv("triangle.csv")
np.random.seed(42)
accident_years = list(range(2015, 2025))
dev_periods = list(range(1, 11))
n_years = len(accident_years)
n_periods = len(dev_periods)

# Age-to-age development factors (realistic chain-ladder factors)
age_to_age_factors = [2.50, 1.45, 1.22, 1.12, 1.07, 1.04, 1.025, 1.015, 1.008]

# Generate realistic initial claims and build the cumulative triangle
initial_claims = np.random.uniform(8000, 15000, n_years)
triangle = np.full((n_years, n_periods), np.nan)
for i in range(n_years):
    triangle[i, 0] = initial_claims[i]
    for j in range(1, n_periods):
        noise = max(np.random.normal(1.0, 0.02), 1.0 / age_to_age_factors[j - 1])
        if i + j >= n_years:
            noise = 1.0  # projected cells follow the factor row exactly (chain ladder)
        triangle[i, j] = triangle[i, j - 1] * age_to_age_factors[j - 1] * noise

df = pd.DataFrame(
    [
        {
            ACCIDENT_YEAR: accident_years[i],
            DEV_PERIOD: dev_periods[j],
            CUMULATIVE: triangle[i, j],
            IS_PROJECTED: (i + j) >= n_years,
            DEV_FACTOR: age_to_age_factors[j] if j < len(age_to_age_factors) else np.nan,
        }
        for i in range(n_years)
        for j in range(n_periods)
    ]
)

# Plot: reads only df and the constants above
cells = pd.DataFrame(
    {
        "x": df[DEV_PERIOD].astype(str),
        "y": df[ACCIDENT_YEAR].astype(str),
        "value": df[CUMULATIVE],
        "projected": df[IS_PROJECTED].fillna(False).astype(bool),
        "label": df[CUMULATIVE].map(lambda v: "" if pd.isna(v) else f"{v:,.0f}"),
    }
)
lo, hi = cells["value"].min(), cells["value"].max()
cells["text_color"] = cells["value"].map(lambda v: text_on(ramp_color(SEQ_FIELDS, (v - lo) / (hi - lo))))

# Axis order: periods left to right, earliest accident year on top, factor row at the bottom
x_order = [str(p) for p in sorted(df[DEV_PERIOD].unique())]
y_order = [FACTOR_ROW] + [str(y) for y in sorted(df[ACCIDENT_YEAR].unique(), reverse=True)]

cells_actual = cells[~cells["projected"]]
cells_projected = cells[cells["projected"]]

# Development factors: one tile per period, "—" where no later period exists
factor_cells = df.drop_duplicates(DEV_PERIOD)
df_factors = pd.DataFrame(
    {
        "x": factor_cells[DEV_PERIOD].astype(str),
        "y": FACTOR_ROW,
        "label": factor_cells[DEV_FACTOR].map(lambda f: "—" if pd.isna(f) else f"{f:.3f}"),
    }
)

# Invisible points that feed the Actual / Projected legend
df_legend = pd.DataFrame({"x": x_order[0], "y": y_order[1], "region": ["Actual", "Projected"]})

# Callout target: the projected cell with the largest cumulative amount; its regular label gives way to it
peak = cells_projected.loc[cells_projected["value"].idxmax()] if len(cells_projected) else None
labelled = cells if peak is None else cells.drop(index=peak.name)
df_peak = (
    pd.DataFrame(
        {"x": [peak["x"]], "y": [peak["y"]], "text": [f"Peak\n{peak['label']}"], "color": [peak["text_color"]]}
    )
    if peak is not None
    else None
)

title = "heatmap-loss-triangle · python · letsplot · anyplot.ai"

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid=element_blank(),
    panel_border=element_blank(),
    axis_line=element_blank(),
    axis_ticks=element_blank(),
    axis_title=element_text(color=INK, size=14, face="bold"),
    axis_text=element_text(color=INK_SOFT, size=12),
    plot_title=element_text(color=INK, size=16, face="bold"),
    plot_subtitle=element_text(color=INK_SOFT, size=12, face="italic"),
    plot_caption=element_text(color=INK_MUTED, size=11),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=13),
    legend_title=element_text(color=INK, size=15, face="bold"),
    legend_position="right",
    plot_margin=[30, 20, 20, 20],
)

# Base flavor: lets-plot exclusive dark theme for dark renders
base_flavor = flavor_darcula() if THEME == "dark" else theme_minimal()

plot = (
    ggplot()
    # Actual cells: border in INK_SOFT (theme-adaptive grey)
    + geom_tile(aes(x="x", y="y", fill="value"), data=cells_actual, color=INK_SOFT, size=1.0)
    # Projected cells: amber border marks the IBNR region
    + geom_tile(aes(x="x", y="y", fill="value"), data=cells_projected, color=ANYPLOT_AMBER, size=1.4)
    # Cell annotations, one layer per text color so each reads against its fill
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=labelled[labelled["text_color"] == TEXT_LIGHT],
        color=TEXT_LIGHT,
        size=4.5,
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=labelled[labelled["text_color"] == TEXT_DARK], color=TEXT_DARK, size=4.5
    )
    # Invisible points for the Actual / Projected legend via guide_legend override_aes
    + geom_point(aes(x="x", y="y", color="region"), data=df_legend, size=0, alpha=0)
    + scale_color_manual(
        values={"Actual": INK_SOFT, "Projected": ANYPLOT_AMBER},
        name="Cell Region",
        guide=guide_legend(override_aes={"size": 8, "alpha": 1, "shape": 15}),
    )
    # Factor row tiles with elevated background
    + geom_tile(aes(x="x", y="y"), data=df_factors, fill=ELEVATED_BG, color=INK_SOFT, size=0.8)
    + geom_text(aes(x="x", y="y", label="label"), data=df_factors, color=INK, size=4.0, fontface="bold")
    # Imprint sequential ramp (fields stops), sampled at 256 even steps
    + scale_fill_gradientn(colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], name="Cumulative\nClaims ($)")
    + scale_x_discrete(limits=x_order)
    + scale_y_discrete(limits=y_order)
    + labs(
        x=DEV_PERIOD,
        y=ACCIDENT_YEAR,
        title=title,
        subtitle="Chain-Ladder Loss Triangle  ·  Actual (grey border) vs Projected (amber border)",
        caption="Bottom row: Age-to-Age Development Factors",
    )
    + ggsize(600, 600)
    + base_flavor
    + anyplot_theme
)
if df_peak is not None:
    plot = plot + geom_text(
        aes(x="x", y="y", label="text"),
        data=df_peak[df_peak["color"] == TEXT_LIGHT],
        color=TEXT_LIGHT,
        size=4.4,
        fontface="bold",
    )
    plot = plot + geom_text(
        aes(x="x", y="y", label="text"),
        data=df_peak[df_peak["color"] == TEXT_DARK],
        color=TEXT_DARK,
        size=4.4,
        fontface="bold",
    )

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
