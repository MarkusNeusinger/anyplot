"""anyplot.ai
waveform-audio: Audio Waveform Plot
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F401
from lets_plot.export import ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks (style guide, "Continuous Data"), blended linearly in sRGB
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
N_BINS = 800  # envelope bins across the width: about one per display pixel at 800 px
LOUD_SHARE = 0.75  # a stretch below this share of the peak level counts as quiet

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# Synthetic audio: 220 Hz tone with harmonics and an attack-sustain-dip-release envelope
np.random.seed(42)
sample_rate = 22050
duration = 1.5
n_samples = int(sample_rate * duration)
time = np.linspace(0, duration, n_samples)

fundamental = 220
signal = (
    0.6 * np.sin(2 * np.pi * fundamental * time)
    + 0.25 * np.sin(2 * np.pi * fundamental * 2 * time)
    + 0.1 * np.sin(2 * np.pi * fundamental * 3 * time)
    + 0.05 * np.sin(2 * np.pi * fundamental * 5 * time)
)

envelope = np.ones(n_samples)
attack_samples = int(0.05 * sample_rate)
release_samples = int(0.3 * sample_rate)
envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
envelope[-release_samples:] = np.linspace(1, 0, release_samples)
envelope[int(0.4 * sample_rate) : int(0.7 * sample_rate)] *= 0.5

signal = signal * envelope
signal = signal / np.max(np.abs(signal))

df = pd.DataFrame({TIME: time, AMPLITUDE: signal})

# Plot: reads only df and the constants above
# Min/max envelope binning keeps every true peak at display resolution (no aliasing)
bin_index = np.arange(len(df)) * min(N_BINS, len(df)) // len(df)
bins = df.groupby(bin_index).agg(t=(TIME, "mean"), low=(AMPLITUDE, "min"), high=(AMPLITUDE, "max"))
bins["spread"] = bins["high"] - bins["low"]
top = bins["high"].max()
bottom = bins["low"].min()

# Sections from the loudness: stretches above/below LOUD_SHARE of the peak level.
# A rolling max over about four cycles removes the wave's own ups and downs.
level = np.maximum(bins["high"], -bins["low"]).rolling(9, center=True, min_periods=1).max()
loud = (level >= LOUD_SHARE * level.max()).to_numpy()
starts = np.flatnonzero(np.diff(loud.astype(int)) != 0) + 1
edges = np.concatenate([[0], starts, [len(bins)]])
runs = pd.DataFrame(
    {"x": [bins["t"].iloc[(a + b - 1) // 2] for a, b in pairwise(edges)], "loud": [loud[a] for a in edges[:-1]]}
)
runs["label"] = np.where(runs["loud"], "Sustain", "Dip")
if not runs["loud"].iloc[0]:
    runs.loc[runs.index[0], "label"] = "Attack"
if not runs["loud"].iloc[-1] and len(runs) > 1:
    runs.loc[runs.index[-1], "label"] = "Release"
runs["y"] = top * 1.07
# one NaN row when the signal has no sections, so the layer still has data and draws nothing
section_df = pd.DataFrame({"x": bins["t"].iloc[starts].tolist() or [np.nan]})

subtitle = "220 Hz fundamental + harmonics · min/max envelope, coloured by local amplitude range"

# Theme-adaptive chrome applied after theme_minimal()
anyplot_chrome = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG),  # noqa: F405
    panel_grid_major_y=element_line(color=GRID_COLOR, size=0.3),  # noqa: F405
    panel_grid_major_x=element_blank(),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    axis_line=element_line(color=INK_SOFT),  # noqa: F405
    plot_title=element_text(color=INK, size=16),  # noqa: F405
    plot_subtitle=element_text(color=INK_SOFT, size=10),  # noqa: F405
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
    legend_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    legend_title=element_text(color=INK, size=12),  # noqa: F405
    legend_position="right",
    plot_margin=[40, 20, 20, 20],
)

plot = (
    ggplot(bins)  # noqa: F405
    # DAW-style vertical bars coloured by local amplitude range (Imprint sequential marks ramp)
    + geom_segment(  # noqa: F405
        mapping=aes(x="t", y="low", xend="t", yend="high", color="spread"),  # noqa: F405
        size=1.5,
        alpha=0.85,
        tooltips=layer_tooltips()  # noqa: F405
        .format("high", ".2f")
        .format("low", ".2f")
        .format("t", ".3f")
        .line("Time: @t s")
        .line("Max: @high")
        .line("Min: @low"),
    )
    # lets-plot's gradientn takes evenly spaced colors, so sample the stops at 256 steps
    + scale_color_gradientn(  # noqa: F405
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name="Amplitude\nrange"
    )
    # Zero reference line
    + geom_hline(yintercept=0, color=INK_MUTED, size=0.5, linetype="dashed")  # noqa: F405
    # Envelope section boundary markers
    + geom_vline(  # noqa: F405
        data=section_df,
        mapping=aes(xintercept="x"),  # noqa: F405
        color=INK_MUTED,
        size=0.4,
        linetype="dotted",
    )
    # Section labels — geom_text size is in mm (~2.845 mm = 1 pt)
    + geom_text(  # noqa: F405
        data=runs,
        mapping=aes(x="x", y="y", label="label"),  # noqa: F405
        size=4,
        color=INK,
        fontface="italic",
    )
    + scale_x_continuous(name=TIME, limits=[df[TIME].min(), df[TIME].max()])  # noqa: F405
    + scale_y_continuous(  # noqa: F405
        name=AMPLITUDE, limits=[bottom * 1.15, top * 1.18], breaks=[-1.0, -0.5, 0.0, 0.5, 1.0]
    )
    + labs(title="waveform-audio · python · letsplot · anyplot.ai", subtitle=subtitle)  # noqa: F405
    # Canvas: 800×450 × scale=4 → 3200×1800 px (landscape 16:9)
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + anyplot_chrome
)

# Save PNG (3200×1800 px) and interactive HTML — path="." keeps files in the current dir
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
