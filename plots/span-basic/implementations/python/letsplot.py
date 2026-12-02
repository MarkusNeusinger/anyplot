""" anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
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
    geom_line,
    geom_rect,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series
ANYPLOT_AMBER = "#DDCC77"  # warning / caution semantic anchor — recession (vertical span)

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Recession keeps the semantic amber anchor; the other spans follow Imprint positions 2, 3, ...
SPAN_COLORS = [ANYPLOT_AMBER, *IMPRINT_PALETTE[1:]]

# Constants
VERTICAL = "vertical"  # the spec's direction value for a span along the x-axis

# Columns: set these to your table's column names
START = "start"  # role: start
END = "end"  # role: end
DIRECTION = "direction"  # role: direction
REGION = "Highlighted Region"  # role: extra
NOTE = "note"  # role: extra
PERIOD = "period"  # role: extra
XMIN = "xmin"  # role: extra
XMAX = "xmax"  # role: extra
YMIN = "ymin"  # role: extra
YMAX = "ymax"  # role: extra
TX = "tx"  # role: extra
TY = "ty"  # role: extra
HJUST = "hjust"  # role: extra
MONTH = "month"  # role: extra
INDEX = "Economic Index (pts)"  # role: extra

# Data: replace this block with your own spans, for example df = pd.read_csv("spans.csv")
# Spans sit on month positions (0 = Jan 2006) for "vertical", on index values for "horizontal"
df = pd.DataFrame(
    {
        START: [24, 42, 95],
        END: [42, 54, 105],
        DIRECTION: ["vertical", "vertical", "horizontal"],
        REGION: ["Recession Period", "Stimulus Response", "Target Range"],
        NOTE: ["Recession\n2008-2009", "Stimulus\nResponse", "Target Range"],
        PERIOD: ["Jan 2008 - Jun 2009", "Jul 2009 - Jun 2010", "95 - 105 index pts"],
    }
)

# Plot
# Underlying series: simulated economic indicator, growth -> recession dip -> recovery
np.random.seed(42)
months = pd.date_range("2006-01", periods=72, freq="ME")
base = np.linspace(105, 90, 24).tolist() + np.linspace(90, 75, 18).tolist() + np.linspace(75, 115, 30).tolist()
series = pd.DataFrame({MONTH: np.arange(len(months)), INDEX: np.array(base) + np.random.randn(len(months)) * 2.5})

x_start, x_end = series[MONTH].min(), series[MONTH].max()
y_min, y_max = series[INDEX].min() - 8, series[INDEX].max() + 8
year_breaks = [int(m) for m in series[MONTH] if months[m].month == 1]
year_labels = [str(months[m].year) for m in year_breaks]

# Each span covers the full extent of the other axis
vertical = df[DIRECTION] == VERTICAL
df[XMIN] = np.where(vertical, df[START], x_start)
df[XMAX] = np.where(vertical, df[END], x_end)
df[YMIN] = np.where(vertical, y_min, df[START])
df[YMAX] = np.where(vertical, y_max, df[END])
# Labels: vertical spans centred above the series, horizontal ones inside the band where the line is below it
df[TX] = np.where(vertical, (df[START] + df[END]) / 2, x_start + 0.45 * (x_end - x_start))
df[TY] = np.where(vertical, series[INDEX].max() + 4, (df[START] + df[END]) / 2)
df[HJUST] = 0.5

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_minor_x=element_blank(),
    panel_grid_major_y=element_line(color=INK, size=0.3),
    panel_grid_minor_y=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=10, face="bold"),
)

plot = (
    ggplot()
    # Highlighted spans, each with its own tooltip in the interactive HTML export
    + geom_rect(
        data=df,
        mapping=aes(xmin=XMIN, xmax=XMAX, ymin=YMIN, ymax=YMAX, fill=REGION, color=REGION),
        alpha=0.22,
        tooltips=layer_tooltips().title(f"@{{{REGION}}}").line(f"@{PERIOD}"),
    )
    # Economic indicator line
    + geom_line(
        data=series,
        mapping=aes(x=MONTH, y=INDEX),
        color=BRAND,
        size=1.8,
        tooltips=layer_tooltips().line(f"Index|@{{{INDEX}}}"),
    )
    # Span label annotations
    + geom_text(data=df, mapping=aes(x=TX, y=TY, label=NOTE, hjust=HJUST), size=4, color=INK, tooltips="none")
    + labs(x="Year", y=INDEX, title="span-basic · python · letsplot · anyplot.ai")
    + scale_fill_manual(values=SPAN_COLORS, limits=list(df[REGION]), name=REGION)
    + scale_color_manual(values=SPAN_COLORS, limits=list(df[REGION]), guide="none")
    + scale_x_continuous(breaks=year_breaks, labels=year_labels, limits=[x_start, x_end], expand=[0, 0])
    + scale_y_continuous(limits=[y_min, y_max], expand=[0, 0])
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save PNG (scale 4x gives 3200 x 1800 px) + HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
