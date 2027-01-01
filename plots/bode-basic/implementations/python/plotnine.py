""" anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import pathlib
import sys


script_dir = str(pathlib.Path(__file__).parent)
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.abspath(script_dir)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_hline,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_log10,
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
GRID_MAJOR = "#D8D7D0" if THEME == "light" else "#3A3A36"
GRID_MINOR = "#E8E7E0" if THEME == "light" else "#2E2E2B"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # transfer function line
MARGIN_RED = IMPRINT_PALETTE[4]  # gain margin (instability distance)
MARGIN_BLUE = IMPRINT_PALETTE[2]  # phase margin

# Constants
REF_MAGNITUDE_DB = 0.0  # unity gain: the gain crossover and the gain-margin baseline
REF_PHASE_DEG = -180.0  # the phase crossover and the phase-margin baseline

# Columns: set these to your table's column names
FREQUENCY_HZ = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE_DB = "Magnitude (dB)"  # role: magnitude_db
PHASE_DEG = "Phase (degrees)"  # role: phase_deg
PANEL = "Panel"  # role: extra
VALUE = "Value"  # role: extra
VALUE_END = "Value end"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order open-loop TF: G(s) = 5 / [(s+1)(0.5s+1)(0.2s+1)], poles at s=-1, -2, -5
frequency_hz = np.logspace(-1.5, 1.5, 600)
jw = 1j * 2 * np.pi * frequency_hz
G = 5.0 / ((jw + 1) * (0.5 * jw + 1) * (0.2 * jw + 1))
df = pd.DataFrame(
    {FREQUENCY_HZ: frequency_hz, MAGNITUDE_DB: 20 * np.log10(np.abs(G)), PHASE_DEG: np.degrees(np.unwrap(np.angle(G)))}
)

# Plot: reads only df and the constants above
freq = df[FREQUENCY_HZ].to_numpy()
magnitude = df[MAGNITUDE_DB].to_numpy()
phase = df[PHASE_DEG].to_numpy()
log_freq = np.log10(freq)

# Crossings by linear interpolation in log frequency between the two samples that straddle the level
mag_gap = magnitude - REF_MAGNITUDE_DB
gc_hits = np.flatnonzero(mag_gap[:-1] * mag_gap[1:] < 0)
phase_gap = phase - REF_PHASE_DEG
pc_hits = np.flatnonzero(phase_gap[:-1] * phase_gap[1:] < 0)

# One tidy long table with a panel column; panel order is the column order of df
panels = [MAGNITUDE_DB, PHASE_DEG]
panel_cat = pd.CategoricalDtype(categories=panels, ordered=True)
both_panels = pd.Categorical(panels, dtype=panel_cat)

long_df = pd.concat(
    [
        pd.DataFrame(
            {FREQUENCY_HZ: freq, VALUE: magnitude, PANEL: pd.Categorical([MAGNITUDE_DB] * len(df), dtype=panel_cat)}
        ),
        pd.DataFrame({FREQUENCY_HZ: freq, VALUE: phase, PANEL: pd.Categorical([PHASE_DEG] * len(df), dtype=panel_cat)}),
    ],
    ignore_index=True,
)

# Reference lines: 0 dB in the magnitude panel, -180 degrees in the phase panel
ref_lines = pd.DataFrame({PANEL: both_panels, VALUE: [REF_MAGNITUDE_DB, REF_PHASE_DEG]})

margin_layers = []

# Gain margin: at the phase crossover, from the magnitude curve up to the 0 dB line
if pc_hits.size:
    i = pc_hits[0]
    t = phase_gap[i] / (phase_gap[i] - phase_gap[i + 1])
    pc_freq = 10 ** (log_freq[i] + t * (log_freq[i + 1] - log_freq[i]))
    mag_at_pc = magnitude[i] + t * (magnitude[i + 1] - magnitude[i])
    gain_margin = REF_MAGNITUDE_DB - mag_at_pc
    gm_seg = pd.DataFrame(
        {
            FREQUENCY_HZ: [pc_freq],
            VALUE: [mag_at_pc],
            VALUE_END: [REF_MAGNITUDE_DB],
            PANEL: pd.Categorical([MAGNITUDE_DB], dtype=panel_cat),
        }
    )
    gm_mark = pd.DataFrame(
        {FREQUENCY_HZ: [pc_freq], VALUE: [mag_at_pc], PANEL: pd.Categorical([MAGNITUDE_DB], dtype=panel_cat)}
    )
    gm_label = pd.DataFrame(
        {
            FREQUENCY_HZ: [pc_freq * 1.3],
            VALUE: [REF_MAGNITUDE_DB - 1.5],
            LABEL: [f"GM = {gain_margin:.1f} dB"],
            PANEL: pd.Categorical([MAGNITUDE_DB], dtype=panel_cat),
        }
    )
    margin_layers += [
        geom_segment(
            gm_seg, aes(x=FREQUENCY_HZ, xend=FREQUENCY_HZ, y=VALUE, yend=VALUE_END), color=MARGIN_RED, size=2.2
        ),
        geom_point(gm_mark, aes(x=FREQUENCY_HZ, y=VALUE), color=MARGIN_RED, fill=MARGIN_RED, size=1.6, shape="s"),
        geom_text(
            gm_label,
            aes(x=FREQUENCY_HZ, y=VALUE, label=LABEL),
            color=MARGIN_RED,
            size=8,
            fontweight="bold",
            ha="left",
            va="top",
        ),
    ]

# Phase margin: at the gain crossover, from the phase curve to the -180 degree line
if gc_hits.size:
    i = gc_hits[0]
    t = mag_gap[i] / (mag_gap[i] - mag_gap[i + 1])
    gc_freq = 10 ** (log_freq[i] + t * (log_freq[i + 1] - log_freq[i]))
    phase_at_gc = phase[i] + t * (phase[i + 1] - phase[i])
    phase_margin = phase_at_gc - REF_PHASE_DEG
    pm_seg = pd.DataFrame(
        {
            FREQUENCY_HZ: [gc_freq],
            VALUE: [REF_PHASE_DEG],
            VALUE_END: [phase_at_gc],
            PANEL: pd.Categorical([PHASE_DEG], dtype=panel_cat),
        }
    )
    pm_mark = pd.DataFrame(
        {FREQUENCY_HZ: [gc_freq], VALUE: [phase_at_gc], PANEL: pd.Categorical([PHASE_DEG], dtype=panel_cat)}
    )
    pm_label = pd.DataFrame(
        {
            FREQUENCY_HZ: [gc_freq / 1.3],
            VALUE: [(phase_at_gc + REF_PHASE_DEG) / 2],
            LABEL: [f"PM = {phase_margin:.0f}°"],
            PANEL: pd.Categorical([PHASE_DEG], dtype=panel_cat),
        }
    )
    margin_layers += [
        geom_segment(
            pm_seg, aes(x=FREQUENCY_HZ, xend=FREQUENCY_HZ, y=VALUE, yend=VALUE_END), color=MARGIN_BLUE, size=2.2
        ),
        geom_point(pm_mark, aes(x=FREQUENCY_HZ, y=VALUE), color=MARGIN_BLUE, fill=MARGIN_BLUE, size=1.6, shape="o"),
        geom_text(
            pm_label,
            aes(x=FREQUENCY_HZ, y=VALUE, label=LABEL),
            color=MARGIN_BLUE,
            size=8,
            fontweight="bold",
            ha="right",
        ),
    ]

# Decade ticks and minor grid lines from the frequency range
f_lo, f_hi = np.nanmin(freq), np.nanmax(freq)
decades = np.arange(np.ceil(np.log10(f_lo)), np.floor(np.log10(f_hi)) + 1)
major_breaks = (10**decades).tolist()
minor_breaks = [
    m * 10**d for d in np.arange(np.floor(np.log10(f_lo)), np.floor(np.log10(f_hi)) + 1) for m in range(2, 10)
]
minor_breaks = [b for b in minor_breaks if f_lo <= b <= f_hi]

title = "bode-basic · python · plotnine · anyplot.ai"

plot = (
    ggplot(long_df, aes(x=FREQUENCY_HZ, y=VALUE))
    + geom_line(size=1.5, color=BRAND, alpha=0.92)
    + geom_hline(ref_lines, aes(yintercept=VALUE), linetype="dashed", color=INK_SOFT, size=0.6, alpha=0.65)
    + facet_wrap("~Panel", ncol=1, scales="free_y")
    + scale_x_log10(breaks=major_breaks, labels=[f"{b:g}" for b in major_breaks], minor_breaks=minor_breaks)
    + scale_y_continuous(labels=lambda lst: [f"{v:.0f}" for v in lst])
    + labs(x=FREQUENCY_HZ, y="", title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_ticks=element_line(color=INK_MUTED, size=0.3),
        plot_title=element_text(size=12, color=INK),
        strip_text=element_text(size=9, color=INK),
        strip_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major=element_line(color=GRID_MAJOR, size=0.25),
        panel_grid_minor=element_line(color=GRID_MINOR, size=0.12),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        panel_spacing_y=0.05,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT),
    )
)

for layer in margin_layers:
    plot = plot + layer

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
