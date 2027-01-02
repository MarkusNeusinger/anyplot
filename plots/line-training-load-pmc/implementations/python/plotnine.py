"""anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove this script's directory from sys.path so 'plotnine' resolves to the installed package
_here = os.path.dirname(os.path.abspath(__file__))
if _here in sys.path:
    sys.path.remove(_here)

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_col,
    geom_hline,
    geom_label,
    geom_line,
    geom_ribbon,
    geom_segment,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_date,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_FATIGUED = "#AE3030"  # Imprint red — semantic: negative form (fatigued)

# Constants
FORM_FRESH = "TSB > 0 (Fresh)"
FORM_FATIGUED = "TSB < 0 (Fatigued)"
TAU_CTL = 42  # days, standard PMC time constant for fitness
TAU_ATL = 7  # days, standard PMC time constant for fatigue

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "CTL (Fitness)"  # role: ctl
ATL = "ATL (Fatigue)"  # role: atl
TSB = "TSB (Form)"  # role: tsb

# Data: replace this block with your own table, for example df = pd.read_csv("pmc.csv")
np.random.seed(42)
n_days = 180
dates = pd.date_range("2024-01-01", periods=n_days, freq="D")

# Weekly training cycles with a recovery week every 4th week
tss_values = np.zeros(n_days)
for i in range(n_days):
    dow = i % 7
    week = i // 7
    if dow == 0:
        tss_values[i] = max(0.0, np.random.normal(15, 10))
    elif week % 4 == 3:
        tss_values[i] = max(0.0, np.random.normal(45, 15))
    elif dow in (2, 5):
        tss_values[i] = max(0.0, np.random.normal(130, 25))
    elif dow in (1, 3, 4):
        tss_values[i] = max(0.0, np.random.normal(80, 20))
    else:
        tss_values[i] = max(0.0, np.random.normal(40, 12))
tss_values = np.clip(tss_values, 0.0, 200.0)

# Standard PMC EWMA; form is previous-day CTL minus previous-day ATL
ctl_alpha = 1.0 - np.exp(-1.0 / TAU_CTL)
atl_alpha = 1.0 - np.exp(-1.0 / TAU_ATL)
ctl = np.zeros(n_days)
atl = np.zeros(n_days)
tsb = np.zeros(n_days)
ctl[0] = tss_values[0] * ctl_alpha
atl[0] = tss_values[0] * atl_alpha
for i in range(1, n_days):
    ctl[i] = ctl[i - 1] + ctl_alpha * (tss_values[i] - ctl[i - 1])
    atl[i] = atl[i - 1] + atl_alpha * (tss_values[i] - atl[i - 1])
    tsb[i] = ctl[i - 1] - atl[i - 1]

df = pd.DataFrame({DATE: dates, TSS: tss_values, CTL: ctl, ATL: atl, TSB: tsb})

# Plot: reads only df and the constants above
SERIES, LOAD, FORM, LO, HI, LABEL, Y, PY = "Series", "Load", "Form", "lo", "hi", "Label", "y", "point_y"
LX = "label_x"
lines = df.melt(id_vars=DATE, value_vars=[CTL, ATL], var_name=SERIES, value_name=LOAD)
lines[SERIES] = pd.Categorical(lines[SERIES], categories=[CTL, ATL], ordered=True)

# Daily TSS bars at their true values; their legend entry shares the fill scale
bars = pd.DataFrame({DATE: df[DATE], TSS: df[TSS], FORM: TSS})
# TSB ribbon split at zero: fresh above, fatigued below
ribbon = pd.concat(
    [
        pd.DataFrame({DATE: df[DATE], LO: 0.0, HI: df[TSB].clip(lower=0.0), FORM: FORM_FRESH}),
        pd.DataFrame({DATE: df[DATE], LO: df[TSB].clip(upper=0.0), HI: 0.0, FORM: FORM_FATIGUED}),
    ],
    ignore_index=True,
)
fill_order = [FORM_FRESH, FORM_FATIGUED, TSS]
ribbon[FORM] = pd.Categorical(ribbon[FORM], categories=fill_order, ordered=True)
bars[FORM] = pd.Categorical(bars[FORM], categories=fill_order, ordered=True)

# Callouts: peak ATL and peak CTL on two rows above the tallest bar, lowest TSB just below its point
tss_top = df[TSS].max()
rise = 0.08 * df[ATL].max()
events = pd.DataFrame(
    {
        DATE: [df.loc[df[ATL].idxmax(), DATE], df.loc[df[TSB].idxmin(), DATE], df.loc[df[CTL].idxmax(), DATE]],
        PY: [df[ATL].max(), df[TSB].min(), df[CTL].max()],
        Y: [tss_top * 1.25, df[TSB].min() - rise, tss_top * 1.10],
        LABEL: ["Peak Fatigue", "Lowest form", "Peak Fitness"],
    }
)

# Labels stay inside the panel: a label near the right edge moves left, its line stays tied to the point
events[LX] = events[DATE].clip(upper=df[DATE].max() - pd.Timedelta(days=12))

# Load axis from the lowest label to above the upper label row, with ticks every 50 (wider on longer axes)
y_lo = events[Y].min() - rise
y_hi = tss_top * 1.36
step = 50 * max(1, round((y_hi - y_lo) / 300))
y_breaks = np.arange(np.ceil(y_lo / step) * step, y_hi, step)

title = "line-training-load-pmc · python · plotnine · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot(bars, aes(x=DATE))
    # Daily TSS as light muted bars near the bottom
    + geom_col(aes(y=TSS, fill=FORM), alpha=0.4, width=0.55, show_legend={"fill": True})
    # TSB ribbon: blue above zero (fresh), red below zero (fatigued)
    + geom_ribbon(aes(x=DATE, ymin=LO, ymax=HI, fill=FORM), data=ribbon, alpha=0.45)
    # Zero reference line separating fresh from fatigued form
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.7, linetype="dashed", show_legend=False)
    # CTL and ATL trend lines
    + geom_line(aes(x=DATE, y=LOAD, color=SERIES), data=lines, size=1.2, show_legend={"color": True, "fill": False})
    # Thin lines tie each callout to its point
    + geom_segment(aes(x=DATE, xend=LX, y=PY, yend=Y), data=events, color=INK_SOFT, size=0.3, show_legend=False)
    # Key event callout labels
    + geom_label(
        aes(x=LX, y=Y, label=LABEL),
        data=events,
        size=8,
        color=INK_SOFT,
        fill=ELEVATED_BG,
        label_padding=0.15,
        label_size=0.3,
        ha="center",
        show_legend=False,
    )
    + scale_color_manual(values={CTL: IMPRINT_PALETTE[0], ATL: IMPRINT_PALETTE[1]}, name="Load")
    + scale_fill_manual(
        values={FORM_FRESH: IMPRINT_PALETTE[2], FORM_FATIGUED: COLOR_FATIGUED, TSS: INK_MUTED}, name="Form / daily load"
    )
    + scale_y_continuous(breaks=y_breaks, limits=(y_lo, y_hi))
    + scale_x_date(date_labels="%b %Y", date_breaks="1 month")
    + labs(title=title, x=DATE, y="Training Stress Score")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        panel_border=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
