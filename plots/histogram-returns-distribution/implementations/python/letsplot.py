"""anyplot.ai
histogram-returns-distribution: Returns Distribution Histogram
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#D9D8D1" if THEME == "light" else "#3A3A37"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

LetsPlot.setup_html()  # noqa: F405

# Constants
N_BINS = 30  # 20-50 bins suit 252+ return observations
TAIL_SIGMAS = 2  # tails start this many standard deviations from the mean

# Columns: set these to your table's column names
DATE = "Date"  # role: date
RETURNS = "Daily Returns (%)"  # role: returns
DENSITY = "Density"  # role: extra
REGION = "Region"  # role: extra
HOVER_RETURN = "hover_return"  # role: extra
HOVER_DENSITY = "hover_density"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("returns.csv")
np.random.seed(42)
n_days = 252
base_returns = np.random.normal(loc=0.0003, scale=0.012, size=n_days)
outlier_mask = np.random.random(n_days) < 0.05
outliers = np.random.normal(loc=0, scale=0.035, size=n_days)
daily_returns = np.where(outlier_mask, outliers, base_returns)
df = pd.DataFrame({DATE: pd.bdate_range("2024-01-02", periods=n_days), RETURNS: daily_returns * 100})

# Plot: reads only df and the constants above
returns = df[RETURNS].dropna()
mean_ret = returns.mean()
std_ret = returns.std(ddof=0)
skewness = stats.skew(returns)
kurtosis = stats.kurtosis(returns)
lower_tail = mean_ret - TAIL_SIGMAS * std_ret
upper_tail = mean_ret + TAIL_SIGMAS * std_ret
tail_label = f"Tail (beyond ±{TAIL_SIGMAS}σ)"
centre_label = f"Normal range (±{TAIL_SIGMAS}σ)"

# One density over all returns, so bars and the fitted curve share a scale
counts, edges = np.histogram(returns, bins=N_BINS, density=True)
centres = (edges[:-1] + edges[1:]) / 2
bins = pd.DataFrame(
    {
        RETURNS: centres,
        DENSITY: counts,
        REGION: np.where((centres < lower_tail) | (centres > upper_tail), tail_label, centre_label),
        HOVER_RETURN: [f"{v:.2f}" for v in centres],
        HOVER_DENSITY: [f"{v:.3g}" for v in counts],
    }
)

# Fitted normal curve over the same range
x_pad = 0.05 * (edges[-1] - edges[0])
x_grid = np.linspace(edges[0] - x_pad, edges[-1] + x_pad, 200)
normal_pdf = stats.norm.pdf(x_grid, loc=mean_ret, scale=std_ret)
curve = pd.DataFrame(
    {
        RETURNS: x_grid,
        DENSITY: normal_pdf,
        HOVER_RETURN: [f"{v:.2f}" for v in x_grid],
        HOVER_DENSITY: [f"{v:.3g}" for v in normal_pdf],
    }
)

stats_text = f"Mean: {mean_ret:.3f}%\nStd Dev: {std_ret:.3f}%\nSkewness: {skewness:.2f}\nKurtosis: {kurtosis:.2f}"

anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major_y=element_line(color=GRID_COLOR, size=0.5),  # noqa: F405
    panel_grid_major_x=element_blank(),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    axis_line=element_line(color=INK_SOFT),  # noqa: F405
    axis_ticks=element_line(color=INK_SOFT),  # noqa: F405
    plot_title=element_text(color=INK, size=16),  # noqa: F405
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
    legend_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    legend_title=element_text(color=INK, size=10),  # noqa: F405
    legend_position=[0.15, 0.85],
)

plot = (
    ggplot(bins, aes(x=RETURNS, y=DENSITY))  # noqa: F405
    + geom_bar(  # noqa: F405
        aes(fill=REGION),  # noqa: F405
        stat="identity",
        width=1,  # fraction of the bin spacing: contiguous bars
        alpha=0.85,
        color=PAGE_BG,
        size=0.5,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{REGION}}}")
        .line(f"Return bin centre: @{HOVER_RETURN}%")
        .line(f"Density: @{HOVER_DENSITY}"),
    )
    + geom_line(  # noqa: F405
        data=curve,
        color=INK,
        size=1.5,
        linetype="dashed",
        tooltips=layer_tooltips()  # noqa: F405
        .title("Fitted normal curve")
        .line(f"Daily return: @{HOVER_RETURN}%")
        .line(f"Density: @{HOVER_DENSITY}"),
    )
    + geom_vline(xintercept=lower_tail, color=IMPRINT_PALETTE[1], size=1, linetype="dotted", alpha=0.8)  # noqa: F405
    + geom_vline(xintercept=upper_tail, color=IMPRINT_PALETTE[1], size=1, linetype="dotted", alpha=0.8)  # noqa: F405
    + scale_fill_manual(values={centre_label: IMPRINT_PALETTE[0], tail_label: IMPRINT_PALETTE[1]}, name=REGION)  # noqa: F405
    + labs(title="histogram-returns-distribution · python · letsplot · anyplot.ai")  # noqa: F405
    + theme_minimal()  # noqa: F405
    + anyplot_theme
    + ggsize(800, 450)  # noqa: F405
    + geom_label(  # noqa: F405
        x=upper_tail + 0.45 * (x_grid[-1] - upper_tail),
        y=normal_pdf.max() * 0.80,
        label=stats_text,
        size=5,
        hjust=0.5,
        fill=ELEVATED_BG,
        color=INK,
        alpha=0.9,
        label_padding=0.5,
        label_size=0.3,
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
