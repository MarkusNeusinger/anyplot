""" anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    ggsize,
    guide_colorbar,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint imprint_seq, fields stops: the density cells fill the panel
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
N_BINS_TIME = 300
N_BINS_VOLTAGE = 180
EMPTY_BELOW = 0.05  # a bin under 5 % of the peak density counts as open eye

# Column constants
TRACE = "Trace"  # role: trace_id
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage

# Data: replace this block with your own table of (trace, time, voltage) samples
np.random.seed(42)
n_traces = 400
samples_per_ui = 150
n_bits_total = 7
n_samples = samples_per_ui * n_bits_total
time_full = np.linspace(0, n_bits_total, n_samples, endpoint=False)
noise_sigma = 0.05
jitter_sigma = 0.03
steepness = 8.0 / 0.7
window = (time_full >= 3.0) & (time_full < 5.0)  # bits 3-5, away from the signal boundaries

frames = []
for trace_id in range(n_traces):
    bits = np.random.randint(0, 2, n_bits_total + 1)
    voltage = np.ones(n_samples) * bits[0]
    for bit_idx in range(1, n_bits_total + 1):
        transition_time = bit_idx + np.random.normal(0, jitter_sigma)
        if bits[bit_idx] != bits[bit_idx - 1]:
            voltage += (bits[bit_idx] - bits[bit_idx - 1]) / (1.0 + np.exp(-steepness * (time_full - transition_time)))
    voltage += np.random.normal(0, noise_sigma, n_samples)
    frames.append(pd.DataFrame({TRACE: trace_id, TIME: time_full[window] - 3.0, VOLTAGE: voltage[window]}))
df = pd.concat(frames, ignore_index=True)

# Plot
# 2D density of all traces, scaled to its peak
time_edges = np.linspace(df[TIME].min(), df[TIME].max() + 1e-9, N_BINS_TIME + 1)
volt_pad = 0.15 * (df[VOLTAGE].max() - df[VOLTAGE].min())
voltage_edges = np.linspace(df[VOLTAGE].min() - volt_pad, df[VOLTAGE].max() + volt_pad, N_BINS_VOLTAGE + 1)
density, _, _ = np.histogram2d(df[TIME], df[VOLTAGE], bins=[time_edges, voltage_edges])
density = density / density.max()
time_centers = (time_edges[:-1] + time_edges[1:]) / 2
voltage_centers = (voltage_edges[:-1] + voltage_edges[1:]) / 2
DENSITY = "Trace Density"
time_grid, voltage_grid = np.meshgrid(time_centers, voltage_centers, indexing="ij")
cells = pd.DataFrame({TIME: time_grid.ravel(), VOLTAGE: voltage_grid.ravel(), DENSITY: density.ravel()})
cells = cells[cells[DENSITY] > 0].reset_index(drop=True)

# Eye measurements: the open run around the centre of the left eye, between the two levels
low_level, high_level = df[VOLTAGE].quantile(0.02), df[VOLTAGE].quantile(0.98)
eye_col = np.argmin(np.abs(time_centers - (time_centers.min() + 0.25 * np.ptp(time_centers))))
eye_row = np.argmin(np.abs(voltage_centers - (low_level + high_level) / 2))


def open_run(is_open, start):
    """First and last index of the run of open bins that contains start."""
    lo = hi = start
    while lo > 0 and is_open[lo - 1]:
        lo -= 1
    while hi < len(is_open) - 1 and is_open[hi + 1]:
        hi += 1
    return lo, hi


v_lo, v_hi = open_run(density[eye_col, :] < EMPTY_BELOW, eye_row)
t_lo, t_hi = open_run(density[:, eye_row] < EMPTY_BELOW, eye_col)
eye_bottom, eye_top = voltage_centers[v_lo], voltage_centers[v_hi]
eye_left, eye_right = time_centers[t_lo], time_centers[t_hi]
eye_height, eye_width = eye_top - eye_bottom, eye_right - eye_left
eye_mid = (eye_top + eye_bottom) / 2

# Measurement annotations, inside the open eye
X0, Y0, X1, Y1, LABEL = "x", "y", "xend", "yend", "label"
tick_x = time_centers[eye_col]
segments = pd.DataFrame(
    {X0: [tick_x, eye_left], Y0: [eye_bottom, eye_mid], X1: [tick_x, eye_right], Y1: [eye_top, eye_mid]}
)
labels = pd.DataFrame(
    {
        X0: [tick_x - 0.03 * eye_width, tick_x + 0.03 * eye_width],
        Y0: [eye_mid + 0.1 * eye_height, eye_mid - 0.1 * eye_height],
        LABEL: [f"Eye Height: {eye_height:.2f} V", f"Eye Width: {eye_width:.2f} UI"],
    }
)

title = "eye-diagram-basic · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot(cells, aes(x=TIME, y=VOLTAGE, fill=DENSITY))
    + geom_tile(
        tooltips=layer_tooltips()
        .line(f"Time: @{{{TIME}}} UI")
        .line(f"Voltage: @{{{VOLTAGE}}} V")
        .format("^fill", ".2f")
        .line("Density: ^fill")
    )
    + geom_segment(aes(x=X0, y=Y0, xend=X1, yend=Y1), data=segments, color=INK, size=1.2, inherit_aes=False)
    + geom_text(
        aes(x=X0, y=Y0, label=LABEL),
        data=labels.iloc[:1],
        color=INK,
        size=5,
        fontface="bold",
        hjust=1,
        inherit_aes=False,
    )
    + geom_text(
        aes(x=X0, y=Y0, label=LABEL),
        data=labels.iloc[1:],
        color=INK,
        size=5,
        fontface="bold",
        hjust=0,
        inherit_aes=False,
    )
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)],
        name=DENSITY.replace(" ", "\n"),
        guide=guide_colorbar(barwidth=10, barheight=200, nbin=256),
    )
    + scale_x_continuous(expand=[0, 0])
    + scale_y_continuous(expand=[0, 0])
    + labs(title=title)
    + theme(
        plot_title=element_text(size=title_size, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK_SOFT),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_ticks=element_blank(),
        axis_tooltip=element_blank(),
        axis_line=element_blank(),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, face="bold", color=INK),
        panel_grid=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[10, 10, 10, 10],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
