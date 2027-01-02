"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem, Span, Whisker
from bokeh.plotting import figure
from scipy.optimize import curve_fit
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — see default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CI_SAMPLES = 200  # parameter draws behind the 95% confidence band
GRID_ALPHA = 0.15

# Columns: set these to your table's column names
CONCENTRATION = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
RESPONSE_SEM = "Response SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
conc_grid = np.array([1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4])
n_conc = len(conc_grid)


def sample_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


# Compound A — potent agonist with EC50 ~100 nM; Compound B — less potent, EC50 ~1 µM
true_a = sample_4pl(conc_grid, 5, 95, 1e-7, 1.2)
sem_a = np.random.uniform(2, 5, n_conc)
raw_a = true_a + np.random.normal(0, 3, n_conc)
true_b = sample_4pl(conc_grid, 8, 85, 1e-6, 1.5)
sem_b = np.random.uniform(2, 6, n_conc)
raw_b = true_b + np.random.normal(0, 3, n_conc)

df = pd.DataFrame(
    {
        COMPOUND: ["Compound A"] * n_conc + ["Compound B"] * n_conc,
        CONCENTRATION: np.concatenate([conc_grid, conc_grid]),
        RESPONSE: np.concatenate([raw_a, raw_b]),
        RESPONSE_SEM: np.concatenate([sem_a, sem_b]),
    }
)

# Plot: reads only df and the constants above
UPPER = f"{RESPONSE} + SEM"
LOWER = f"{RESPONSE} - SEM"
df[UPPER] = df[RESPONSE] + df[RESPONSE_SEM]
df[LOWER] = df[RESPONSE] - df[RESPONSE_SEM]


def logistic_4pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


compounds = list(df[COMPOUND].dropna().unique())
x_lo = df[CONCENTRATION].min() / 10**0.5
x_hi = df[CONCENTRATION].max() * 10**0.5
conc_smooth = np.logspace(np.log10(x_lo), np.log10(x_hi), 300)

title = "curve-dose-response · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=CONCENTRATION,
    y_axis_label=RESPONSE,
    x_axis_type="log",
    x_range=(x_lo, x_hi),
    y_range=(-5, 108),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

fits = {}
legend_items = []
for i, compound in enumerate(compounds):
    color = IMPRINT_PALETTE[i]
    rows = df[df[COMPOUND] == compound].dropna(subset=[CONCENTRATION, RESPONSE, RESPONSE_SEM])
    if len(rows) <= 4:  # a 4PL needs more points than parameters
        continue
    popt, pcov = curve_fit(
        logistic_4pl,
        rows[CONCENTRATION].to_numpy(),
        rows[RESPONSE].to_numpy(),
        p0=[rows[RESPONSE].min(), rows[RESPONSE].max(), rows[CONCENTRATION].median(), 1],
        maxfev=10000,
    )
    first_fit = not fits
    fits[compound] = popt
    bottom, top, ec50, hill = popt
    half_response = bottom + (top - bottom) / 2

    # Confidence band — first compound, 95% CI via parameter covariance sampling
    if first_fit:
        ci_samples = np.array(
            [logistic_4pl(conc_smooth, *np.random.multivariate_normal(popt, pcov)) for _ in range(CI_SAMPLES)]
        )
        band_source = ColumnDataSource(
            data={
                "conc": conc_smooth,
                "lower": np.percentile(ci_samples, 2.5, axis=0),
                "upper": np.percentile(ci_samples, 97.5, axis=0),
            }
        )
        band = p.varea(x="conc", y1="lower", y2="upper", source=band_source, fill_alpha=0.15, fill_color=color)
        band_item = LegendItem(label=f"95% CI ({compound})", renderers=[band])
        band_color = color

    # Fitted curve
    curve_source = ColumnDataSource(data={"conc": conc_smooth, "response": logistic_4pl(conc_smooth, *popt)})
    line = p.line("conc", "response", source=curve_source, line_width=5, line_color=color)

    # Data points with SEM error bars
    points = ColumnDataSource(rows)
    whisker = Whisker(
        base=CONCENTRATION, upper=UPPER, lower=LOWER, source=points, line_color=color, line_width=3, line_alpha=0.7
    )
    whisker.upper_head.line_color = color
    whisker.upper_head.size = 14
    whisker.lower_head.line_color = color
    whisker.lower_head.size = 14
    p.add_layout(whisker)
    scatter = p.scatter(CONCENTRATION, RESPONSE, source=points, size=18, color=color, line_color=PAGE_BG, line_width=2)
    p.add_tools(
        HoverTool(
            renderers=[scatter],
            tooltips=[
                (COMPOUND, f"@{{{COMPOUND}}}"),
                (CONCENTRATION, f"@{{{CONCENTRATION}}}{{%.1e}}"),
                (RESPONSE, f"@{{{RESPONSE}}}{{%.1f}}"),
                (RESPONSE_SEM, f"@{{{RESPONSE_SEM}}}{{%.1f}}"),
            ],
            formatters={
                f"@{{{CONCENTRATION}}}": "printf",
                f"@{{{RESPONSE}}}": "printf",
                f"@{{{RESPONSE_SEM}}}": "printf",
            },
        )
    )

    # EC50 reference lines — vertical and horizontal meeting on the curve
    p.add_layout(
        Span(location=ec50, dimension="height", line_color=color, line_width=2, line_dash="dashed", line_alpha=0.5)
    )
    p.line(
        [x_lo, ec50], [half_response, half_response], line_color=color, line_width=2, line_dash="dashed", line_alpha=0.5
    )
    p.add_layout(
        Label(
            x=ec50 / 1.5 if first_fit else ec50 * 1.3,
            y=half_response + 6 if first_fit else half_response - 12,
            text=f"EC₅₀ = {ec50:.1e} M",
            text_align="right" if first_fit else "left",
            text_font_size="34pt",
            text_color=color,
            text_font_style="bold",
        )
    )
    legend_items.append(LegendItem(label=f"{compound} (Hill = {hill:.1f})", renderers=[line, scatter]))

# Asymptote reference lines and labels (first compound)
if fits:
    first_compound = next(iter(fits))
    short_name = first_compound.removeprefix("Compound ")
    bottom_a, top_a = fits[first_compound][:2]
    for level in (top_a, bottom_a):
        p.add_layout(
            Span(
                location=level,
                dimension="width",
                line_color=band_color,
                line_width=2,
                line_dash="dashed",
                line_alpha=0.5,
            )
        )
    p.add_layout(
        Label(
            x=fits[first_compound][2] / 10,
            y=top_a + 2,
            text=f"{short_name} top ({top_a:.0f}%)",
            text_font_size="34pt",
            text_color=band_color,
            text_font_style="italic",
        )
    )
    p.add_layout(
        Label(
            x=x_hi / 3,
            y=bottom_a - 7,
            text=f"{short_name} bottom ({bottom_a:.0f}%)",
            text_align="right",
            text_font_size="34pt",
            text_color=band_color,
            text_font_style="italic",
        )
    )
    legend_items.append(band_item)

# Potency comparison: the compound with the lowest EC50 versus the highest
by_ec50 = sorted(fits, key=lambda c: fits[c][2])
if len(by_ec50) > 1:
    fold_diff = fits[by_ec50[-1]][2] / fits[by_ec50[0]][2]
    p.add_layout(
        Label(
            x=x_hi / 1.4,
            y=20,
            text=f"{by_ec50[0]} is {fold_diff:.0f}× more potent",
            text_align="right",
            text_font_size="34pt",
            text_color=INK_MUTED,
            text_font_style="italic",
        )
    )

# Legend — top-left avoids crowding near the plateau (top-right)
legend = Legend(items=legend_items, location="top_left")
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.95
legend.border_line_color = INK_SOFT
legend.border_line_width = 1
legend.spacing = 14
legend.padding = 24
legend.glyph_width = 50
legend.glyph_height = 36
p.add_layout(legend)

# Style — theme-adaptive chrome (canonical bokeh sizing: 50pt / 42pt / 34pt)
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_alpha = GRID_ALPHA
p.ygrid.grid_line_alpha = GRID_ALPHA
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK

# Save — HTML interactive artifact + Selenium PNG screenshot
output_file(f"plot-{THEME}.html")
save(p)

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
# Override viewport to exact canvas dimensions (window size includes browser chrome)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"mobile": False, "width": W, "height": H, "deviceScaleFactor": 1}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
