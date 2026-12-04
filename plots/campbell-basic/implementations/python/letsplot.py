"""anyplot.ai
campbell-basic: Campbell Diagram
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-28
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#D8D7D0" if THEME == "light" else "#3A3A36"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRIT_COLOR = IMPRINT_PALETTE[4]  # #AE3030 — semantic: danger/resonance risk
MODE_COLORS = [c for c in IMPRINT_PALETTE if c != CRIT_COLOR]

# Constants
ENGINE_ORDERS = [1, 2, 3]  # excitation orders drawn as lines from the origin
RPM_PER_HZ = 60  # one revolution per second is 60 RPM

# Columns: set these to your table's column names
SPEED = "Rotational Speed (RPM)"  # role: speed
MODES = ["1st Bending", "1st Torsional", "2nd Bending", "2nd Torsional", "Axial"]  # role: frequency_mode_
ENGINE_ORDER = "Engine Order"  # role: engine_order
CRITICAL_SPEED = "Critical Speed (RPM)"  # role: critical_speeds
FREQUENCY = "Frequency (Hz)"  # role: extra
MODE = "Natural Frequency"  # role: extra
INTERSECTION = "Intersection"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("modes.csv")
np.random.seed(42)
n_points = 80
speed = np.linspace(0, 6000, n_points)
# Natural frequencies drift with speed (gyroscopic effects): (start Hz, slope Hz/RPM, noise)
mode_params = [(25, 0.0035, 0.15), (48, -0.0030, 0.12), (72, 0.0045, 0.18), (88, 0.0012, 0.14), (105, -0.0025, 0.10)]
df = pd.DataFrame(
    {
        SPEED: speed,
        **{
            name: start + slope * speed + np.random.normal(0, noise, n_points)
            for name, (start, slope, noise) in zip(MODES, mode_params, strict=True)
        },
    }
)

# Plot: reads only df and the constants above
speed_max = df[SPEED].max()
freq_max = np.nanmax(df[MODES].to_numpy()) * 1.15
modes_df = df.melt(id_vars=SPEED, value_vars=MODES, var_name=MODE, value_name=FREQUENCY)

# Engine order lines (freq = order x RPM / 60), clipped where they leave the plot
eo_frames, label_rows, critical_rows = [], [], []
for order in ENGINE_ORDERS:
    order_label = f"{order}×"
    line_end = min(speed_max, freq_max * RPM_PER_HZ / order)
    line_speed = np.linspace(0, line_end, len(df))
    eo_frames.append(
        pd.DataFrame({SPEED: line_speed, FREQUENCY: order * line_speed / RPM_PER_HZ, ENGINE_ORDER: order_label})
    )
    # Label just above a shallow line near the origin, or past the end of a line that leaves through the top
    if order * speed_max / RPM_PER_HZ > freq_max:
        label_x, label_y = line_end + 0.04 * speed_max, 0.96 * freq_max
    else:
        label_x = 0.2 * speed_max / order
        label_y = order * label_x / RPM_PER_HZ + 0.02 * freq_max
    label_rows.append({SPEED: label_x, FREQUENCY: label_y, ENGINE_ORDER: order_label})

    # Critical speeds: linear interpolation of each crossing of this order line with a mode curve
    eo_at = order * df[SPEED].to_numpy() / RPM_PER_HZ
    for mode in MODES:
        diff = eo_at - df[mode].to_numpy()
        for idx in np.where(diff[:-1] * diff[1:] < 0)[0]:
            t = abs(diff[idx]) / (abs(diff[idx]) + abs(diff[idx + 1]))
            crit_speed = df[SPEED].iloc[idx] + t * (df[SPEED].iloc[idx + 1] - df[SPEED].iloc[idx])
            crit_freq = order * crit_speed / RPM_PER_HZ
            if crit_freq <= freq_max:
                critical_rows.append(
                    {CRITICAL_SPEED: crit_speed, FREQUENCY: crit_freq, INTERSECTION: f"{mode} × {order_label}"}
                )
eo_df = pd.concat(eo_frames, ignore_index=True)
eo_label_df = pd.DataFrame(label_rows)
crit_df = pd.DataFrame(critical_rows, columns=[CRITICAL_SPEED, FREQUENCY, INTERSECTION])

# Shaded resonance zones around each critical speed
zone_df = pd.DataFrame(
    {
        "xmin": crit_df[CRITICAL_SPEED] - 0.025 * speed_max,
        "xmax": crit_df[CRITICAL_SPEED] + 0.025 * speed_max,
        "ymin": crit_df[FREQUENCY] - 0.025 * freq_max,
        "ymax": crit_df[FREQUENCY] + 0.025 * freq_max,
    }
)

plot = (
    ggplot()
    + geom_rect(
        data=zone_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=CRIT_COLOR,
        alpha=0.08,
        color="transparent",
    )
    + geom_line(data=eo_df, mapping=aes(x=SPEED, y=FREQUENCY, linetype=ENGINE_ORDER), color=INK_MUTED, size=0.9)
    + geom_line(
        data=modes_df,
        mapping=aes(x=SPEED, y=FREQUENCY, color=MODE),
        size=2.5,
        tooltips=layer_tooltips()
        .line(f"@{{{MODE}}}")
        .line(f"Speed|@{{{SPEED}}} RPM")
        .line(f"Freq|@{{{FREQUENCY}}} Hz"),
    )
    + geom_point(
        data=crit_df,
        mapping=aes(x=CRITICAL_SPEED, y=FREQUENCY),
        color=CRIT_COLOR,
        fill=CRIT_COLOR,
        size=8,
        shape=18,
        tooltips=layer_tooltips()
        .title("Critical Speed")
        .line(f"@{{{INTERSECTION}}}")
        .line(f"Speed|@{{{CRITICAL_SPEED}}} RPM")
        .line(f"Freq|@{{{FREQUENCY}}} Hz"),
    )
    + geom_text(
        data=eo_label_df,
        mapping=aes(x=SPEED, y=FREQUENCY, label=ENGINE_ORDER),
        color=INK_MUTED,
        size=4,
        fontface="bold",
    )
    + scale_color_manual(values=MODE_COLORS, limits=MODES)
    + scale_linetype_manual(values=["dashed", "longdash", "dotdash"], limits=eo_label_df[ENGINE_ORDER].tolist())
    + scale_y_continuous(limits=[0, freq_max], expand=[0.01, 0])
    + scale_x_continuous(limits=[0, speed_max], expand=[0.01, 0], format=",d")
    + guides(linetype=guide_legend(override_aes={"color": INK_MUTED}))
    + labs(
        title="campbell-basic · python · letsplot · anyplot.ai",
        subtitle="Red diamonds mark critical speeds where engine order lines cross natural frequency modes",
        x=SPEED,
        y=FREQUENCY,
        caption="Data: synthetic rotordynamic model | Shaded zones indicate resonance risk regions",
    )
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID_COLOR, size=0.4),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        plot_title=element_text(color=INK, size=16, face="bold", hjust=0.5),
        plot_subtitle=element_text(color=INK_MUTED, size=11, hjust=0.5),
        plot_caption=element_text(color=INK_MUTED, size=10, face="italic"),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11, face="bold"),
        plot_margin=[20, 20, 20, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
