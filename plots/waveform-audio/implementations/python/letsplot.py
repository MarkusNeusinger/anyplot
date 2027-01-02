"""anyplot.ai
waveform-audio: Audio Waveform Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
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

# Imprint sequential marks ramp, sampled at 256 even steps
# (lets-plot's gradientn takes evenly spaced colors only, so the stop positions are baked in)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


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


# Constants
LOWEST_HZ = 200  # lowest tone in Hz: a bar spans two strides of one cycle of it each

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude
SECTION = "Section"  # role: extra
BIN_TIME = "bin_time"  # role: extra
BIN_MIN = "bin_min"  # role: extra
BIN_MAX = "bin_max"  # role: extra
BIN_X0 = "bin_x0"  # role: extra
BIN_X1 = "bin_x1"  # role: extra
BIN_RANGE = "Amplitude\nRange"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
# Synthetic audio: 220 Hz tone with harmonics under an attack-sustain-dip-sustain-release envelope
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
dip_start, dip_end = int(0.4 * sample_rate), int(0.7 * sample_rate)
envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
envelope[-release_samples:] = np.linspace(1, 0, release_samples)
envelope[dip_start:dip_end] *= 0.5

section = np.full(n_samples, "Sustain", dtype=object)
section[:attack_samples] = "Attack"
section[dip_start:dip_end] = "Dip"
section[-release_samples:] = "Release"

signal = signal * envelope
signal = signal / np.max(np.abs(signal))

df = pd.DataFrame({TIME: time, AMPLITUDE: signal, SECTION: section})

# Plot
# Overlapping min/max bars: each bar spans two strides (half overlap with each neighbor) and at least
# one full cycle of the lowest tone, so its range is steady and no moire bands appear
sample_rate = 1 / df[TIME].diff().median()
stride_samples = math.ceil(sample_rate / LOWEST_HZ)
n_bars = (len(df) - 1) // stride_samples + 1
stride = (len(df) - 1) / (n_bars - 1)  # samples between bar centers, at least one cycle
centers = np.arange(n_bars) * stride
amp = df[AMPLITUDE].to_numpy()
t_all = df[TIME].to_numpy()
windows = [(max(math.ceil(c - stride), 0), min(math.floor(c + stride), len(df) - 1)) for c in centers]
bins = pd.DataFrame(
    {
        BIN_TIME: np.interp(centers, np.arange(len(df)), t_all).round(3),
        BIN_MIN: [amp[lo : hi + 1].min() for lo, hi in windows],
        BIN_MAX: [amp[lo : hi + 1].max() for lo, hi in windows],
        BIN_X0: [
            t_all[lo] if lo == 0 else np.interp(c - stride, np.arange(len(df)), t_all)
            for (lo, _), c in zip(windows, centers, strict=True)
        ],
        BIN_X1: [
            t_all[hi] if hi == len(df) - 1 else np.interp(c + stride, np.arange(len(df)), t_all)
            for (_, hi), c in zip(windows, centers, strict=True)
        ],
    }
)
bins[BIN_RANGE] = bins[BIN_MAX] - bins[BIN_MIN]
bins[BIN_MIN] = bins[BIN_MIN].round(2)
bins[BIN_MAX] = bins[BIN_MAX].round(2)

# Sections: boundaries where the label changes, label at the middle of each run
run_id = (df[SECTION] != df[SECTION].shift()).cumsum()
runs = df.groupby(run_id).agg(start=(TIME, "min"), end=(TIME, "max"), label=(SECTION, "first"))
peak = df[AMPLITUDE].abs().max()
section_df = pd.DataFrame({"x": runs["start"].iloc[1:].to_numpy(), "y0": -peak, "y1": peak})
ann_data = pd.DataFrame({"x": (runs["start"] + runs["end"]) / 2, "y": peak * 1.07, "label": runs["label"]})

subtitle = "220 Hz fundamental + harmonics · ASR envelope with a mid-note amplitude dip"

# Theme-adaptive chrome applied after theme_minimal()
anyplot_chrome = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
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
    + geom_rect(  # noqa: F405
        mapping=aes(xmin=BIN_X0, xmax=BIN_X1, ymin=BIN_MIN, ymax=BIN_MAX, fill=BIN_RANGE),  # noqa: F405
        size=0,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"Time: @{BIN_TIME} s")
        .line(f"Max: @{BIN_MAX}")
        .line(f"Min: @{BIN_MIN}"),
    )
    + scale_fill_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)])  # noqa: F405
    # Zero reference line
    + geom_hline(yintercept=0, color=INK_MUTED, size=0.5, linetype="dashed", tooltips="none")  # noqa: F405
    # Envelope section boundary markers, ending below the section labels
    + geom_segment(  # noqa: F405
        data=section_df,
        mapping=aes(x="x", y="y0", xend="x", yend="y1"),  # noqa: F405
        color=INK_MUTED,
        size=0.4,
        linetype="dotted",
        tooltips="none",
    )
    # Section labels — geom_text size is in mm (~2.845 mm = 1 pt)
    + geom_text(  # noqa: F405
        data=ann_data,
        mapping=aes(x="x", y="y", label="label"),  # noqa: F405
        size=4,
        color=INK,
        fontface="italic",
        tooltips="none",
    )
    + scale_x_continuous(name=TIME, limits=[0, df[TIME].max()])  # noqa: F405
    + scale_y_continuous(  # noqa: F405
        name=AMPLITUDE, limits=[-peak * 1.15, peak * 1.18], breaks=[-1.0, -0.5, 0.0, 0.5, 1.0]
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
