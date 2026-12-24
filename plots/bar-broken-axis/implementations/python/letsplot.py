""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os
import textwrap

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — every bar takes it

# Columns: set these to your table's column names
SERVICE = "Service"  # role: category
LATENCY = "p95 response time (ms)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
df = pd.DataFrame(
    {
        SERVICE: ["Auth", "Catalog", "Search", "Cart", "Checkout", "User Profile", "Notifications", "Inventory"],
        LATENCY: [42, 65, 88, 31, 1460, 54, 23, 76],
    }
)

# Plot: reads only df and the constants above
values = df[LATENCY].to_numpy(dtype=float)
known = np.sort(values[np.isfinite(values)])
n_bars = len(df)

# Widest gap between the sorted values: the axis skips the empty range inside it
split = int(np.argmax(np.diff(known))) if len(known) > 1 else 0
low_top, high_bottom = known[split], known[min(split + 1, len(known) - 1)]

# One tick step for both parts (1-2-5 rule over the lower part)
raw_step = max(low_top, 1.0) / 5
magnitude = 10 ** np.floor(np.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)

# Skip limits: whole ticks clearly inside the gap
lower_limit = (np.floor(low_top / step) + 1) * step
if lower_limit - low_top < 0.25 * step:
    lower_limit += step
upper_limit = (np.ceil(high_bottom / step) - 1) * step
if high_bottom - upper_limit < 0.25 * step:
    upper_limit -= step
has_break = upper_limit - lower_limit >= 2 * step
if not has_break:
    lower_limit = upper_limit = np.ceil(known[-1] / step) * step

gap = 0.75 * step if has_break else 0.0  # drawn space of the break; stands for no units
shift = lower_limit + gap - upper_limit  # display offset of the upper part
top_value = np.ceil((known[-1] + 0.6 * step) / step) * step
top_display = top_value + shift if has_break else top_value

# Bar pieces: the lower piece up to the lower limit, the upper piece above the gap
x = np.arange(n_bars, dtype=float)
cut = values > lower_limit if has_break else np.zeros(n_bars, dtype=bool)
half_width = 0.35
pieces = pd.DataFrame(
    {
        "x_left": x - half_width,
        "x_right": x + half_width,
        "y_bottom": 0.0,
        "y_top": np.where(cut, lower_limit, values),
        SERVICE: df[SERVICE],
        LATENCY: df[LATENCY],
    }
)
upper = pd.DataFrame(
    {
        "x_left": x[cut] - half_width,
        "x_right": x[cut] + half_width,
        "y_bottom": lower_limit + gap,
        "y_top": values[cut] + shift,
        SERVICE: df[SERVICE][cut],
        LATENCY: df[LATENCY][cut],
    }
)
pieces = pd.concat([pieces, upper], ignore_index=True).dropna(subset=["y_top"])

# Value labels on top of every bar (above the upper piece of a cut bar)
labels = pd.DataFrame({"x": x, "y": np.where(cut, values + shift, values), "text": [f"{v:,.0f}" for v in values]})
labels = labels[np.isfinite(values)]

# Break marks: parallel slashes at both cut ends of the axis and of each cut bar
axis_x = -0.6
rise = 0.18 * gap
slash_rows = []
if has_break:
    for y_cut in (lower_limit, lower_limit + gap):
        slash_rows.append((axis_x - 0.12, y_cut - rise, axis_x + 0.12, y_cut + rise))
        for xc in x[cut]:
            slash_rows.append((xc - half_width - 0.06, y_cut - rise, xc + half_width + 0.06, y_cut + rise))
slashes = pd.DataFrame(slash_rows, columns=["x0", "y0", "x1", "y1"])

# Value axis drawn as a line in two parts, plus the baseline from that axis
axis_parts = pd.DataFrame(
    {
        "x0": [axis_x, axis_x, axis_x],
        "y0": [0.0, lower_limit + gap, 0.0],
        "x1": [axis_x, axis_x, n_bars - 0.45],
        "y1": [lower_limit, top_display, 0.0] if has_break else [top_display, top_display, 0.0],
    }
)

# Ticks on both sides of the gap, none inside it
lower_ticks = np.arange(0, lower_limit + step / 2, step)
upper_ticks = np.arange(upper_limit, top_value + step / 2, step) if has_break else np.array([])
tick_positions = list(lower_ticks) + list(upper_ticks + shift)
tick_labels = [f"{t:,.0f}" for t in lower_ticks] + [f"{t:,.0f}" for t in upper_ticks]

skip_text = (
    f"Axis skips {lower_limit:,.0f} to {upper_limit:,.0f} ms; cut bars are marked with slashes"
    if has_break
    else "No axis break needed"
)
bar_tooltips = layer_tooltips().title(f"@{{{SERVICE}}}").line(f"@|@{{{LATENCY}}}")

plot = (
    ggplot()
    + geom_rect(
        aes(xmin="x_left", xmax="x_right", ymin="y_bottom", ymax="y_top"),
        data=pieces,
        fill=BRAND,
        color=BRAND,
        size=0,
        tooltips=bar_tooltips,
    )
    + geom_segment(
        aes(x="x0", y="y0", xend="x1", yend="y1"), data=axis_parts, color=INK_SOFT, size=1.0, tooltips="none"
    )
    + geom_segment(aes(x="x0", y="y0", xend="x1", yend="y1"), data=slashes, color=INK_SOFT, size=1.2, tooltips="none")
    + geom_text(aes(x="x", y="y", label="text"), data=labels, vjust=0, nudge_y=0.12 * step, size=6, color=INK)
    + scale_x_continuous(
        name=SERVICE,
        breaks=list(x),
        labels=[textwrap.fill(str(name), 12, break_long_words=False) for name in df[SERVICE]],
        limits=[axis_x - 0.15, n_bars - 0.45],
        expand=[0, 0],
    )
    + scale_y_continuous(
        name=LATENCY, breaks=tick_positions, labels=tick_labels, limits=[0, top_display], expand=[0, 0]
    )
    + labs(title="bar-broken-axis · python · letsplot · anyplot.ai", subtitle=skip_text)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        plot_title=element_text(color=INK, size=16),
        plot_subtitle=element_text(color=INK_SOFT, size=11),
        plot_margin=[20, 30, 20, 20],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
