"""anyplot.ai
heatmap-loss-triangle: Actuarial Loss Development Triangle
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_identity,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_minimal,
)


# Imprint palette — theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
PROJECTED_ALPHA = 0.35  # opacity of the projected (estimated) cells

# Columns: set these to your table's column names
ACCIDENT_YEAR = "Accident Year"  # role: accident_year
DEV_PERIOD = "Development Period (Years)"  # role: development_period
AMOUNT = "Cumulative Amount"  # role: cumulative_amount
IS_PROJECTED = "Is Projected"  # role: is_projected
DEV_FACTOR = "Dev Factor"  # role: development_factor

# Data: replace this block with your own table, for example df = pd.read_csv("triangle.csv")
np.random.seed(42)
accident_years = list(range(2015, 2025))
development_periods = list(range(1, 11))
n_years = len(accident_years)
n_periods = len(development_periods)

# 2019 is a catastrophe year with ~50% higher initial claims
base_claims = np.array([3200, 3450, 3100, 3600, 5200, 3500, 3900, 4100, 3700, 4200])
age_factors = np.array([2.50, 1.60, 1.30, 1.15, 1.08, 1.05, 1.03, 1.02, 1.01])

cumulative = np.zeros((n_years, n_periods))
for i in range(n_years):
    cumulative[i, 0] = base_claims[i] + np.random.normal(0, 100)
    for j in range(1, n_periods):
        noise = 1 + np.random.normal(0, 0.02)
        cumulative[i, j] = cumulative[i, j - 1] * age_factors[j - 1] * noise
cumulative = np.round(cumulative, 0)

# Chain-ladder: volume-weighted age-to-age factors from the observed upper-left triangle,
# then each projected cell is the cell to its left times the factor of that step
factors = np.array(
    [cumulative[: n_years - 1 - j, j + 1].sum() / cumulative[: n_years - 1 - j, j].sum() for j in range(n_periods - 1)]
)
for i in range(n_years):
    for j in range(n_years - i, n_periods):
        cumulative[i, j] = np.round(cumulative[i, j - 1] * factors[j - 1])
cumulative = cumulative.astype(int)

rows = []
for i, ay in enumerate(accident_years):
    for j, dp in enumerate(development_periods):
        rows.append(
            {
                ACCIDENT_YEAR: ay,
                DEV_PERIOD: dp,
                AMOUNT: cumulative[i, j],
                IS_PROJECTED: (i + j) >= n_years,
                # factor linking this period to the next one; the last period has none
                DEV_FACTOR: factors[j] if j < n_periods - 1 else np.nan,
            }
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
df["label"] = df[AMOUNT].apply(lambda v: f"{v:,}")
df["region"] = df[IS_PROJECTED].map({False: "Actual", True: "Projected"})

# Cell annotation color: pick the ink with better contrast against the tile as it is drawn
ramp = LinearSegmentedColormap.from_list("imprint_seq", [(p, c) for p, c in SEQ_FIELDS])
page_rgb = np.array(to_rgb(PAGE_BG))
amount_pos = (df[AMOUNT] - df[AMOUNT].min()) / (df[AMOUNT].max() - df[AMOUNT].min())
alpha = np.where(df[IS_PROJECTED], PROJECTED_ALPHA, 1.0)
tile_rgb = np.array([ramp(p)[:3] for p in amount_pos]) * alpha[:, None] + page_rgb * (1 - alpha[:, None])


def luminance(rgb):
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


dark_ink, light_ink = "#1A1A17", "#F0EFE8"
lum = luminance(tile_rgb)
contrast_dark = (lum + 0.05) / (luminance(np.array(to_rgb(dark_ink))) + 0.05)
contrast_light = (luminance(np.array(to_rgb(light_ink))) + 0.05) / (lum + 0.05)
df["text_color"] = np.where(contrast_dark >= contrast_light, dark_ink, light_ink)

# Development factors in a separate row below the triangle, centred between the periods they link
dev_factor_y = df[ACCIDENT_YEAR].max() + 1.3
df_dev = df.dropna(subset=[DEV_FACTOR]).drop_duplicates(DEV_PERIOD)
df_dev = pd.DataFrame(
    {
        DEV_PERIOD: df_dev[DEV_PERIOD] + 0.5,
        ACCIDENT_YEAR: dev_factor_y,
        "label": df_dev[DEV_FACTOR].map(lambda f: f"{f:.2f}"),
    }
)
periods = sorted(df[DEV_PERIOD].unique())
years = sorted(df[ACCIDENT_YEAR].unique())

plot = (
    ggplot(df, aes(x=DEV_PERIOD, y=ACCIDENT_YEAR))
    + geom_tile(aes(fill=AMOUNT, alpha="region"), color=PAGE_BG, size=0.8)
    + geom_text(aes(label="label", color="text_color"), size=4.2)
    + geom_text(
        aes(x=DEV_PERIOD, y=ACCIDENT_YEAR, label="label"),
        data=df_dev,
        size=4.2,
        color=BRAND,
        fontweight="bold",
        inherit_aes=False,
    )
    # Imprint sequential ramp for fields: green (low magnitude) to deep violet-blue (high magnitude)
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS], values=[p for p, _ in SEQ_FIELDS], name="Cumulative\nAmount"
    )
    + scale_alpha_manual(values={"Actual": 1.0, "Projected": PROJECTED_ALPHA}, name="Region")
    + guides(alpha=guide_legend(override_aes={"fill": BRAND}))
    + scale_color_identity()
    + scale_x_continuous(breaks=periods, labels=[str(d) for d in periods], expand=(0, 0.5))
    + scale_y_reverse(
        breaks=years + [dev_factor_y], labels=[str(y) for y in years] + [DEV_FACTOR], expand=(0, 0.2, 0, 1.0)
    )
    + labs(
        x=DEV_PERIOD,
        y=ACCIDENT_YEAR,
        title="heatmap-loss-triangle · python · plotnine · anyplot.ai",
        subtitle="Cumulative Paid Claims — Actual vs Projected  ·  Development Factors shown below",
    )
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT),
        plot_margin=0.02,
        axis_title=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_box_margin=0,
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
