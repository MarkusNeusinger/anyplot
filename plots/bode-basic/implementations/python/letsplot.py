"""anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import ggsave
from scipy import signal


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_MAIN = IMPRINT_PALETTE[0]  # brand green — main frequency response line
COLOR_GM = IMPRINT_PALETTE[3]  # ochre — gain margin annotation
COLOR_PM = IMPRINT_PALETTE[2]  # blue — phase margin annotation

# Constants
GAIN_REF_DB = 0  # the 0 dB line a Bode plot is read against
PHASE_REF_DEG = -180  # the phase line that defines the phase margin

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (°)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# 3rd-order system G(s) = 500 / ((s+20)(s²+2s+25)): complex poles (wn=5, ζ=0.2) give the resonance peak
system = signal.TransferFunction([500.0], np.polymul([1, 20], [1, 2.0, 25]))
omega = np.logspace(-1, 2.5, 500)
_, mag_db, phase_deg = signal.bode(system, omega)
df = pd.DataFrame({FREQUENCY: omega / (2 * np.pi), MAGNITUDE: mag_db, PHASE: phase_deg})

# Plot: reads only df and the constants above
frequency_hz = df[FREQUENCY].to_numpy()
mag = df[MAGNITUDE].to_numpy()
phase = df[PHASE].to_numpy()


def crossing(values, target):
    """Frequency and interpolated index fraction where values first cross target, else None."""
    hits = np.where(np.diff(np.sign(values - target)))[0]
    if len(hits) == 0:
        return None
    i = hits[0]
    t = abs(values[i] - target) / (abs(values[i] - target) + abs(values[i + 1] - target))
    return i, t, frequency_hz[i] + t * (frequency_hz[i + 1] - frequency_hz[i])


gc = crossing(mag, GAIN_REF_DB)  # gain crossover
pc = crossing(phase, PHASE_REF_DEG)  # phase crossover
if gc is not None:
    i, t, freq_gc = gc
    phase_at_gc = phase[i] + t * (phase[i + 1] - phase[i])
    phase_margin = phase_at_gc - PHASE_REF_DEG
if pc is not None:
    i, t, freq_pc = pc
    mag_at_pc = mag[i] + t * (mag[i + 1] - mag[i])
    gain_margin = GAIN_REF_DB - mag_at_pc

# Theme-adaptive chrome
anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major=element_line(color=RULE, size=0.3),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12, face="bold"),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    axis_line=element_line(color=INK_SOFT, size=0.5),  # noqa: F405
    plot_title=element_text(color=INK, size=16, hjust=0.5, face="bold"),  # noqa: F405
    plot_margin=[20, 20, 5, 15],
)

# --- Magnitude plot ---
mag_low = mag.min()
mag_span = mag.max() - mag_low
mag_plot = (
    ggplot(df, aes(x=FREQUENCY, y=MAGNITUDE))  # noqa: F405
    + geom_line(  # noqa: F405
        color=COLOR_MAIN,
        size=1.0,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"Freq: @{{{FREQUENCY}}} Hz")
        .line(f"Mag: @{{{MAGNITUDE}}} dB"),
    )
    + geom_hline(yintercept=GAIN_REF_DB, color=INK_SOFT, size=0.5, linetype="dashed")  # noqa: F405
    + scale_x_log10()  # noqa: F405
    + scale_y_continuous(limits=[mag_low - 0.05 * mag_span, mag.max() + 0.08 * mag_span])  # noqa: F405
    + labs(x="", title="bode-basic · python · letsplot · anyplot.ai")  # noqa: F405
    + anyplot_theme
)

if pc is not None:
    gm_seg = pd.DataFrame({"x": [freq_pc], "y": [mag_at_pc], "xend": [freq_pc], "yend": [GAIN_REF_DB]})
    gm_pts = pd.DataFrame({"x": [freq_pc, freq_pc], "y": [GAIN_REF_DB, mag_at_pc]})
    gm_label = pd.DataFrame(
        {"x": [freq_pc * 3.5], "y": [mag_at_pc - 0.1 * mag_span], "label": [f"GM = {gain_margin:.1f} dB"]}
    )
    mag_plot = (
        mag_plot
        + geom_vline(xintercept=freq_pc, color=COLOR_GM, size=0.4, linetype="dotted", alpha=0.6)  # noqa: F405
        + geom_segment(  # noqa: F405
            aes(x="x", y="y", xend="xend", yend="yend"),  # noqa: F405
            data=gm_seg,
            color=COLOR_GM,
            size=0.7,
            arrow=arrow(type="closed", length=5, ends="both"),  # noqa: F405
        )
        + geom_point(aes(x="x", y="y"), data=gm_pts, color=COLOR_GM, size=4, shape=18)  # noqa: F405
        + geom_label(  # noqa: F405
            aes(x="x", y="y", label="label"),  # noqa: F405
            data=gm_label,
            size=5,
            color=COLOR_GM,
            fill=ELEVATED_BG,
            label_padding=0.3,
            label_r=0.15,
            fontface="bold",
        )
    )

if gc is not None:
    gc_mag_pt = pd.DataFrame({"x": [freq_gc], "y": [GAIN_REF_DB]})
    mag_plot = mag_plot + geom_point(aes(x="x", y="y"), data=gc_mag_pt, color=COLOR_PM, size=4, shape=18)  # noqa: F405

# --- Phase plot ---
phase_plot = (
    ggplot(df, aes(x=FREQUENCY, y=PHASE))  # noqa: F405
    + geom_line(  # noqa: F405
        color=COLOR_MAIN,
        size=1.0,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"Freq: @{{{FREQUENCY}}} Hz")
        .line(f"Phase: @{{{PHASE}}}°"),
    )
    + geom_hline(yintercept=PHASE_REF_DEG, color=INK_SOFT, size=0.5, linetype="dashed")  # noqa: F405
    + scale_x_log10()  # noqa: F405
    + anyplot_theme
)

if gc is not None:
    pm_seg = pd.DataFrame({"x": [freq_gc], "y": [phase_at_gc], "xend": [freq_gc], "yend": [PHASE_REF_DEG]})
    pm_pts = pd.DataFrame({"x": [freq_gc, freq_gc], "y": [PHASE_REF_DEG, phase_at_gc]})
    pm_label = pd.DataFrame(
        {"x": [freq_gc * 2.5], "y": [phase_at_gc + 0.07 * np.ptp(phase)], "label": [f"PM = {phase_margin:.1f}°"]}
    )
    phase_plot = (
        phase_plot
        + geom_vline(xintercept=freq_gc, color=COLOR_PM, size=0.4, linetype="dotted", alpha=0.6)  # noqa: F405
        + geom_segment(  # noqa: F405
            aes(x="x", y="y", xend="xend", yend="yend"),  # noqa: F405
            data=pm_seg,
            color=COLOR_PM,
            size=0.7,
            arrow=arrow(type="closed", length=5, ends="both"),  # noqa: F405
        )
        + geom_point(aes(x="x", y="y"), data=pm_pts, color=COLOR_PM, size=4, shape=18)  # noqa: F405
        + geom_label(  # noqa: F405
            aes(x="x", y="y", label="label"),  # noqa: F405
            data=pm_label,
            size=5,
            color=COLOR_PM,
            fill=ELEVATED_BG,
            label_padding=0.3,
            label_r=0.15,
            fontface="bold",
        )
    )

if pc is not None:
    pc_phase_pt = pd.DataFrame({"x": [freq_pc], "y": [PHASE_REF_DEG]})
    phase_plot = phase_plot + geom_point(aes(x="x", y="y"), data=pc_phase_pt, color=COLOR_GM, size=4, shape=18)  # noqa: F405

# Combine panels vertically; the composite carries the page color so the inter-panel gap and edges are not white
combined = (
    ggbunch(plots=[mag_plot, phase_plot], regions=[(0, 0, 1, 0.48, 0, 0), (0, 0.52, 1, 0.48, 0, 0)])  # noqa: F405
    + ggsize(800, 450)  # noqa: F405
    + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))  # noqa: F405
)

ggsave(combined, f"plot-{THEME}.png", path=".", scale=4)
ggsave(combined, f"plot-{THEME}.html", path=".")
