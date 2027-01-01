"""anyplot.ai
violin-box: Violin Plot with Embedded Box Plot
Library: bokeh 3.10.1 | Python 3.14.10
Quality: pending | Updated: 2026-11-09
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
STUDY_METHOD = "Study Method"  # role: group
TEST_SCORE = "Test Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
lecture = np.random.normal(72, 12, 120)  # standard distribution
flipped = np.concatenate([np.random.normal(78, 8, 100), [48, 52, 95, 98]])  # outliers at both ends
self_study = np.random.normal(65, 15, 120)  # wider spread
peer_tutoring = np.concatenate([np.random.normal(80, 6, 90), np.random.normal(55, 3, 20), [38, 40, 42]])  # bimodal
df = pd.DataFrame(
    {
        STUDY_METHOD: ["Lecture"] * len(lecture)
        + ["Flipped Classroom"] * len(flipped)
        + ["Self-Study"] * len(self_study)
        + ["Peer Tutoring"] * len(peer_tutoring),
        # Test scores live on a 0–100 scale
        TEST_SCORE: np.clip(np.concatenate([lecture, flipped, self_study, peer_tutoring]), 0, 100),
    }
)

# Plot: reads only df and the constants above
scores = df.dropna(subset=[STUDY_METHOD, TEST_SCORE]).astype({STUDY_METHOD: str, TEST_SCORE: float})
methods = list(scores[STUDY_METHOD].unique())

p = figure(
    width=3200,
    height=1800,
    title="violin-box · python · bokeh · anyplot.ai",
    x_axis_label=STUDY_METHOD,
    y_axis_label=TEST_SCORE,
    x_range=methods,
    y_range=Range1d(
        scores[TEST_SCORE].min() - 0.1 * np.ptp(scores[TEST_SCORE]),
        scores[TEST_SCORE].max() + 0.1 * np.ptp(scores[TEST_SCORE]),
    ),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Theme-adaptive styling
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_color = INK
p.title.text_font_size = "50pt"

p.xaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_font_size = "42pt"

p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_font_size = "34pt"

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Grid styling - subtle
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Violin width scaling (share of category spacing on each side)
violin_width = 0.38
box_width = 0.08
cap_width = 0.05

outlier_mask = pd.Series(False, index=scores.index)
box_renderers = []

# Draw violins with embedded box plots for each category
for i, method in enumerate(methods):
    group_scores = scores[scores[STUDY_METHOD] == method][TEST_SCORE]
    values = group_scores.to_numpy()
    n = len(values)

    # Compute KDE using Gaussian kernel (Silverman's rule for bandwidth)
    kde = gaussian_kde(values)
    bandwidth = kde.factor * values.std(ddof=1)

    # Tails end one bandwidth past the data range
    y_grid = np.linspace(values.min() - bandwidth, values.max() + bandwidth, 100)
    density = kde(y_grid)

    # Scale density to violin width
    density_scaled = density / density.max() * violin_width

    # Create violin shape (mirrored on both sides) in categorical offset format
    xs_left = [(method, float(-d)) for d in density_scaled]
    xs_right = [(method, float(d)) for d in density_scaled[::-1]]

    violin_color = IMPRINT_PALETTE[i]
    p.patch(
        xs_left + xs_right,
        list(y_grid) + list(y_grid[::-1]),
        fill_color=violin_color,
        fill_alpha=0.6,
        line_color=violin_color,
        line_width=3,
    )

    # Compute box plot statistics
    q1 = np.percentile(values, 25)
    median = np.percentile(values, 50)
    q3 = np.percentile(values, 75)
    iqr_val = q3 - q1
    # Whiskers end at the most extreme measured score within 1.5 IQR of the box
    whisker_low = values[values >= q1 - 1.5 * iqr_val].min()
    whisker_high = values[values <= q3 + 1.5 * iqr_val].max()

    # Draw box inside violin (IQR from Q1 to Q3)
    box_sources = ColumnDataSource(
        {
            "left": [(method, -box_width)],
            "right": [(method, box_width)],
            "top": [q3],
            "bottom": [q1],
            "group": [method],
            "median": [median],
            "q1": [q1],
            "q3": [q3],
            "low": [whisker_low],
            "high": [whisker_high],
        }
    )
    box_renderers.append(
        p.quad(
            left="left",
            right="right",
            top="top",
            bottom="bottom",
            source=box_sources,
            fill_color=violin_color,
            fill_alpha=0.9,
            line_color=INK,
            line_width=3,
        )
    )

    # Draw median line
    p.segment(
        x0=[(method, -box_width * 1.3)],
        y0=[median],
        x1=[(method, box_width * 1.3)],
        y1=[median],
        line_color=INK,
        line_width=5,
    )

    # Whiskers (vertical lines from box to whisker limits) with caps
    p.segment(
        x0=[method, method],
        y0=[q1, q3],
        x1=[method, method],
        y1=[whisker_low, whisker_high],
        line_color=INK_SOFT,
        line_width=3,
    )
    p.segment(
        x0=[(method, -cap_width), (method, -cap_width)],
        y0=[whisker_low, whisker_high],
        x1=[(method, cap_width), (method, cap_width)],
        y1=[whisker_low, whisker_high],
        line_color=INK_SOFT,
        line_width=3,
    )

    # Mark outliers beyond the whiskers
    outlier_mask |= (scores[STUDY_METHOD] == method) & (
        (scores[TEST_SCORE] < whisker_low) | (scores[TEST_SCORE] > whisker_high)
    )

# Draw all outliers at their values
outlier_renderer = None
if outlier_mask.any():
    outlier_renderer = p.scatter(
        x=STUDY_METHOD,
        y=TEST_SCORE,
        source=ColumnDataSource(scores[outlier_mask]),
        size=22,
        fill_color=PAGE_BG,
        line_color=INK,
        line_width=3,
        marker="circle",
    )

# Legend: neutral proxy glyphs (no data), so no key reads as belonging to one group
# (one point far below the fixed y range: clipped from the plot, drawn in the legend)
proxy_x, proxy_y = [methods[0]], [p.y_range.start - 1000]
proxy_violin = p.scatter(
    proxy_x, proxy_y, marker="square", size=40, fill_color=INK_SOFT, fill_alpha=0.6, line_color=INK_SOFT, line_width=3
)
proxy_box = p.scatter(
    proxy_x, proxy_y, marker="square", size=40, fill_color=INK_SOFT, fill_alpha=0.9, line_color=INK, line_width=3
)
proxy_median = p.scatter(proxy_x, proxy_y, marker="dash", size=44, line_color=INK, line_width=5)

p.add_tools(
    HoverTool(
        renderers=box_renderers,
        tooltips=[
            ("Method", "@group"),
            ("Median", "@median{0.0}"),
            ("Q1 – Q3", "@q1{0.0} – @q3{0.0}"),
            ("Whiskers", "@low{0.0} – @high{0.0}"),
        ],
    )
)
p.add_tools(
    HoverTool(
        renderers=[outlier_renderer] if outlier_renderer is not None else [],
        tooltips=[("Method", f"@{{{STUDY_METHOD}}}"), ("Outlier score", f"@{{{TEST_SCORE}}}{{0.0}}")],
    )
)
legend_items = [
    LegendItem(label="Distribution (KDE)", renderers=[proxy_violin]),
    LegendItem(label="IQR (Q1–Q3)", renderers=[proxy_box]),
    LegendItem(label="Median", renderers=[proxy_median]),
]
if outlier_renderer is not None:
    legend_items.append(LegendItem(label="Outliers", renderers=[outlier_renderer]))

legend = Legend(items=legend_items, location="top_right")
legend.label_text_color = INK_SOFT
legend.label_text_font_size = "34pt"
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
legend.glyph_height = 50
legend.glyph_width = 50
legend.spacing = 20
legend.padding = 30
p.add_layout(legend, "right")

# Save HTML output
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)

driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
