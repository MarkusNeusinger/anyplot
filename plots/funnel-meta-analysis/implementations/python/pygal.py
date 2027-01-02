"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first categorical series always #009E73
IMPRINT_GREEN = "#009E73"  # position 1 — high-precision studies
IMPRINT_LAVENDER = "#C475FD"  # position 2 — low-precision studies

# Constants
NULL_EFFECT = 0.0  # log odds ratio of no effect
CI_Z = 1.96  # pseudo 95% confidence limits
PRECISE_SE = 0.15  # studies below this standard error count as high-precision

STUDY = "Study"  # role: study
EFFECT_SIZE = "Log Odds Ratio (Effect Size)"  # role: effect_size
STD_ERROR = "Standard Error (precision ↑)"  # role: std_error

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# 15 RCTs comparing drug vs placebo; low-precision studies lean right (publication bias)
df = pd.DataFrame(
    {
        STUDY: [
            "Adams 2018",
            "Baker 2019",
            "Chen 2019",
            "Davis 2020",
            "Evans 2020",
            "Foster 2021",
            "Garcia 2021",
            "Harris 2022",
            "Ibrahim 2022",
            "Jones 2022",
            "Kim 2023",
            "Lee 2023",
            "Martinez 2023",
            "Nelson 2024",
            "O'Brien 2024",
        ],
        EFFECT_SIZE: [
            -0.50,
            -0.42,
            -0.68,
            -0.46,
            -0.25,
            -0.55,
            -0.48,
            -0.44,
            -0.38,
            -0.20,
            -0.72,
            -0.43,
            -0.08,
            -0.51,
            -0.58,
        ],
        STD_ERROR: [0.08, 0.11, 0.17, 0.09, 0.16, 0.21, 0.13, 0.07, 0.22, 0.18, 0.26, 0.10, 0.23, 0.12, 0.24],
    }
)

# Plot
# Fixed-effect pooled estimate (inverse-variance weights)
studies = df.dropna(subset=[EFFECT_SIZE, STD_ERROR])
pooled_effect = float(np.average(studies[EFFECT_SIZE], weights=1 / studies[STD_ERROR] ** 2))
se_top = float(studies[STD_ERROR].max() * 1.15)
funnel_lo = pooled_effect - CI_Z * se_top
funnel_hi = pooled_effect + CI_Z * se_top
precise = studies[STD_ERROR] < PRECISE_SE

# Style — theme-adaptive chrome + Imprint palette
# Structural reference lines (CI, pooled effect, null) use INK tokens;
# data series (study groups) use Imprint categorical positions 1 and 3.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        INK_MUTED,  # 0: CI left boundary (structural line, not a data category)
        INK_MUTED,  # 1: CI right boundary (hidden from legend)
        INK,  # 2: Pooled effect line (structural reference)
        INK_SOFT,  # 3: Null effect line (structural reference)
        IMPRINT_GREEN,  # 4: High-precision studies — Imprint position 1
        IMPRINT_LAVENDER,  # 5: Low-precision studies — Imprint position 2
    ),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    font_family="Helvetica, Arial, sans-serif",
    opacity=".9",
    opacity_hover="1",
)

# Chart — 3200×1800 landscape canvas
chart = pygal.XY(
    width=3200,
    height=1800,
    explicit_size=True,
    title="funnel-meta-analysis · python · pygal · anyplot.ai",
    x_title=EFFECT_SIZE,
    y_title=STD_ERROR,
    style=custom_style,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=30,
    dots_size=14,
    stroke=False,
    show_y_guides=True,
    show_x_guides=False,
    margin=120,
    inverse_y_axis=True,
    truncate_legend=-1,
    x_value_formatter=lambda x: f"{x:.2f}",
    y_value_formatter=lambda y: f"{y:.2f}",
    y_labels=[{"value": float(v), "label": f"{v:.2f}"} for v in np.linspace(0, se_top, 7)],
    print_values=False,
    print_zeroes=False,
    range=(0, se_top),
    xrange=(
        min(funnel_lo, studies[EFFECT_SIZE].min()) - 0.02 * se_top / 0.3,
        max(funnel_hi, NULL_EFFECT) + 0.03 * se_top / 0.3,
    ),
    spacing=30,
    tooltip_border_radius=8,
    css=[
        "file://style.css",
        "file://graph.css",
        # Reference lines at 3200 px: the global rule beats the stroke_style widths
        "inline:.serie-0 .line, .serie-1 .line { stroke-width: 5px !important; stroke-dasharray: 24, 16 !important; }",
        "inline:.serie-2 .line { stroke-width: 9px !important; }",
        "inline:.serie-3 .line { stroke-width: 5px !important; stroke-dasharray: 24, 16 !important; }",
        # Hide the solid axis line pygal draws at x = 0, so the null line's dashes show
        "inline:.axis.x .guides .line:not(.guide) { stroke: none !important; }",
    ],
)

# Funnel boundaries — pseudo 95% CI diagonal lines
se_values = np.linspace(0, se_top, 60)
funnel_left = [(float(pooled_effect - CI_Z * se), float(se)) for se in se_values]
chart.add(
    "Pseudo 95% limits (dashed diagonals)",
    funnel_left,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "dasharray": "24, 16"},
    formatter=lambda x: "",
)

funnel_right = [(float(pooled_effect + CI_Z * se), float(se)) for se in se_values]
chart.add(
    None,
    funnel_right,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "dasharray": "24, 16"},
    formatter=lambda x: "",
)

# Vertical line at pooled effect (solid, prominent)
chart.add(
    f"Pooled effect {pooled_effect:.2f} (solid line)",
    [(pooled_effect, 0.0), (pooled_effect, se_top)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 9},
    formatter=lambda x: "",
)

# Vertical dashed line at null effect
chart.add(
    f"No effect {NULL_EFFECT:g} (dashed vertical line)",
    [(NULL_EFFECT, 0.0), (NULL_EFFECT, se_top)],
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "dasharray": "24, 16"},
    formatter=lambda x: "",
)

# High-precision studies — larger markers, tightly clustered near pooled effect
hp_points = [
    {"value": (r[EFFECT_SIZE], r[STD_ERROR]), "label": f"{r[STUDY]}: LOR={r[EFFECT_SIZE]:.2f}, SE={r[STD_ERROR]:.2f}"}
    for _, r in studies[precise].iterrows()
]
chart.add("High-precision studies", hp_points, stroke=False, dots_size=24, formatter=lambda x: "")

# Low-precision studies — smaller markers, rightward asymmetry signals publication bias
lp_points = [
    {"value": (r[EFFECT_SIZE], r[STD_ERROR]), "label": f"{r[STUDY]}: LOR={r[EFFECT_SIZE]:.2f}, SE={r[STD_ERROR]:.2f}"}
    for _, r in studies[~precise].iterrows()
]
chart.add("Low-precision studies", lp_points, stroke=False, dots_size=18, formatter=lambda x: "")

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
