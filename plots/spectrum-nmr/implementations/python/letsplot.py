"""anyplot.ai
spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_hline,
    geom_line,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_reverse,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

# Constants
PEAK_THRESHOLD = 0.3  # a local maximum above this intensity counts as a signal line
GROUP_GAP = 0.5  # signal lines closer than this (ppm) belong to one multiplet
ASSIGNMENTS = ["TMS", "CH₃ (triplet)", "OH (singlet)", "CH₂ (quartet)"]  # multiplets by rising shift

# Columns: set these to your table's column names
SHIFT = "δ Chemical Shift (ppm)"  # role: chemical_shift
INTENSITY = "Intensity (a.u.)"  # role: intensity

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Synthetic 1H NMR spectrum of ethanol (CH3CH2OH)
rng = np.random.default_rng(42)
ppm = np.linspace(5.0, -0.5, 5000)
w = 0.008  # Lorentzian half-width for sharp peaks
j = 0.06  # J-coupling in ppm

# (center, amplitude, half-width): TMS reference, CH3 triplet 1:2:1, OH singlet, CH2 quartet 1:3:3:1
lines = [(0.0, 1.0, w)]
lines += [(1.18 + k * j, amp, w) for k, amp in [(-1, 0.75), (0, 1.5), (1, 0.75)]]
lines += [(2.61, 0.6, 0.012)]  # broader due to exchange
lines += [(3.69 + k * j, amp, w) for k, amp in [(-1.5, 0.4), (-0.5, 1.2), (0.5, 1.2), (1.5, 0.4)]]

# Sum of Lorentzians A * w^2 / ((x - c)^2 + w^2) plus subtle baseline noise
signal = sum(amp * hw**2 / ((ppm - c) ** 2 + hw**2) for c, amp, hw in lines)
intensity = np.clip(signal + rng.normal(0, 0.003, len(ppm)), 0, None)

df = pd.DataFrame({SHIFT: ppm, INTENSITY: intensity})

# Plot
# Peak labels: one per multiplet, found from df, placed above its tallest line
y = df[INTENSITY].to_numpy()
is_peak = (y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:]) & (y[1:-1] > PEAK_THRESHOLD)
lines_found = df.iloc[1:-1][is_peak].sort_values(SHIFT)
group_id = (lines_found[SHIFT].diff() > GROUP_GAP).cumsum()
groups = lines_found.groupby(group_id.to_numpy())
label_x = groups[SHIFT].agg(lambda s: (s.min() + s.max()) / 2)
label_y = groups[INTENSITY].max() + 0.1 * df[INTENSITY].max()
peak_labels = pd.DataFrame(
    {
        "x": label_x.to_numpy(),
        "y": label_y.to_numpy(),
        "label": [
            f"{ASSIGNMENTS[i] if i < len(ASSIGNMENTS) else 'Signal'}\n{round(x, 2) + 0.0:.2f} ppm"
            for i, x in enumerate(label_x)
        ],
    }
)
LABEL_X, LABEL_Y, LABEL_TEXT = "x", "y", "label"  # columns of peak_labels

# Interactive tooltips — distinctly lets-plot (not available in plotnine)
spectrum_tooltips = layer_tooltips().line(f"δ: @{{{SHIFT}}} ppm").line(f"Intensity: @{{{INTENSITY}}} a.u.")

# geom_area fill gives distinctive spectrum appearance; tooltips add interactive HTML layer
plot = (
    ggplot(df, aes(x=SHIFT, y=INTENSITY))
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_area(fill=BRAND, alpha=0.15)
    + geom_line(color=BRAND, size=1.2, tooltips=spectrum_tooltips)
    + labs(title="Ethanol ¹H NMR · spectrum-nmr · python · letsplot · anyplot.ai")
    + scale_x_reverse(limits=[df[SHIFT].min(), df[SHIFT].max()])
    + scale_y_continuous(limits=[0, df[INTENSITY].max() * 1.3], expand=[0.02, 0])
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        axis_ticks=element_blank(),
        plot_margin=[30, 40, 20, 20],
    )
    + ggsize(800, 450)
)

# Labels only when a signal was found (an empty layer has no x column to map)
if len(peak_labels):
    plot += geom_text(
        data=peak_labels, mapping=aes(x=LABEL_X, y=LABEL_Y, label=LABEL_TEXT), size=4.5, color=INK, fontface="bold"
    )

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
