"""anyplot.ai
curve-dose-response: Pharmacological Dose-Response Curve
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.optimize import curve_fit


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per compound in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
def four_pl(x, bottom, top, ec50, hill):
    return bottom + (top - bottom) / (1 + (ec50 / x) ** hill)


def fmt_concentration(log_val):
    """Format log10 concentration to human-readable units for interactive tooltips."""
    val = 10 ** float(log_val)
    if val >= 1e-6:
        return f"{val * 1e6:.1f} µM"
    if val >= 1e-9:
        return f"{val * 1e9:.1f} nM"
    return f"{val * 1e12:.1f} pM"


# Columns: set these to your table's column names
CONC = "Concentration (M)"  # role: concentration
RESPONSE = "Response (%)"  # role: response
COMPOUND = "Compound"  # role: compound
SEM = "Response SEM (%)"  # role: response_sem

# Data: replace this block with your own table, for example df = pd.read_csv("dose_response.csv")
np.random.seed(42)
concentrations = np.logspace(-9, -4, 8)
# (name, bottom, top, EC50, Hill slope, SEM range): a potent and a moderate agonist
compounds = [("AX-417", 5, 95, 1e-7, 1.2, (2, 5)), ("AX-522", 10, 85, 1e-6, 0.9, (2, 6))]
frames = []
for name, bottom, top, ec50, hill, sem_range in compounds:
    sem = np.random.uniform(*sem_range, len(concentrations))
    true_response = four_pl(concentrations, bottom, top, ec50, hill)
    frames.append(
        pd.DataFrame(
            {CONC: concentrations, RESPONSE: true_response + np.random.normal(0, sem), COMPOUND: name, SEM: sem}
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: fit each compound, then layer curves, points, CI, references and error bars
groups = list(df[COMPOUND].unique())
colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
tables = {g: df[df[COMPOUND] == g].dropna(subset=[CONC, RESPONSE]) for g in groups}

fits = {}
for g in groups:
    t = tables[g]
    top_guess = t[RESPONSE].max()
    ec50_guess = np.median(t[CONC])
    # bounds select the trust-region solver, which also fits tables with fewer rows than parameters
    bounds = ([-np.inf, -np.inf, 0, 0], np.inf)
    fits[g] = curve_fit(four_pl, t[CONC], t[RESPONSE], p0=[0, top_guess, ec50_guess, 1], bounds=bounds, maxfev=10000)

# Smooth curves span half a decade beyond the measured concentrations
log_conc_all = np.log10(df[CONC])
log_smooth = np.linspace(log_conc_all.min() - 0.5, log_conc_all.max() + 0.5, 200)
conc_smooth = 10**log_smooth
x_lo, x_hi = log_smooth[0], log_smooth[-1]

# 95% CI for the first compound via covariance sampling
ci_group = groups[0]
popt_ci, pcov_ci = fits[ci_group]
np.random.seed(99)
param_samples = np.random.multivariate_normal(popt_ci, np.nan_to_num(pcov_ci, posinf=0, neginf=0), size=200)
fit_ensemble = np.array([four_pl(conc_smooth, *p) for p in param_samples])
ci_lower = np.percentile(fit_ensemble, 2.5, axis=0)
ci_upper = np.percentile(fit_ensemble, 97.5, axis=0)
ci_color = (
    f"rgba({int(colors[ci_group][1:3], 16)}, {int(colors[ci_group][3:5], 16)}, {int(colors[ci_group][5:7], 16)}, 0.40)"
)

# Series colors follow the order in which the series are added below
series_colors = (
    [colors[g] for g in groups]  # fitted curves
    + [colors[g] for g in groups]  # data points
    + [ci_color]  # 95% CI band
    + [colors[g] for g in groups]  # EC50 references
    + [colors[g] for g in groups]  # asymptotes, one per compound
    + [colors[g] for g in groups]  # error bars
)

# Style: canonical pygal sizing for the 3200×1800 canvas
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(series_colors),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    stroke_opacity="1",
    font_family="sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="curve-dose-response · python · pygal · anyplot.ai",
    x_title="Concentration (log scale)",
    y_title=RESPONSE,
    show_dots=False,
    stroke=True,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=28,
    x_label_rotation=0,
    truncate_legend=-1,
    range=(0, 105),
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        # pygal's own .line rule outranks the series stroke width: set the curves and the band outline here
        "inline:.series.serie-0 .line, .series.serie-1 .line { stroke-width: 10px !important; }",
        "inline:.series.serie-4 .line { stroke-width: 0 !important; }",
        "inline:.series.serie-4 .fill { fill-opacity: 1; }",
    ],
    print_values=False,
    value_formatter=lambda y: f"{y:.1f}%",
    x_value_formatter=fmt_concentration,
)

# A filled series normally fills down to the axis; the CI band is a closed polygon, so fill it as drawn
chart._fill = lambda values: values

# Restrict y-axis ticks to 5 clean quartile levels: reduces grid clutter
chart.y_labels = [0, 25, 50, 75, 100]

# Fitted curves (solid, prominent: primary data layer)
for g in groups:
    bottom, top, ec50, hill = fits[g][0]
    chart.add(
        f"{g}  EC₅₀={ec50:.1e} M, Hill={hill:.1f}",
        list(zip(log_smooth.tolist(), four_pl(conc_smooth, *fits[g][0]).tolist(), strict=True)),
        show_dots=False,
        stroke_style={"width": 10, "linecap": "round", "linejoin": "round"},
    )

# Data points (scatter, no connecting line)
for g in groups:
    t = tables[g]
    chart.add(
        f"{g} data ± SEM",
        list(zip(np.log10(t[CONC]).tolist(), t[RESPONSE].tolist(), strict=True)),
        stroke=False,
        show_dots=True,
        dots_size=14,
    )

# 95% CI: one closed polygon (upper bound forward, lower bound back), filled and without outline
band = list(zip(log_smooth.tolist(), ci_upper.tolist(), strict=True)) + list(
    zip(log_smooth[::-1].tolist(), ci_lower[::-1].tolist(), strict=True)
)
chart.add(f"95% CI ({ci_group})", band + band[:1], show_dots=False, fill=True, stroke=True)

# EC50 reference lines: vertical + horizontal crosshair per compound
for i, g in enumerate(groups):
    bottom, top, ec50, hill = fits[g][0]
    half = bottom + (top - bottom) / 2
    log_ec50 = np.log10(ec50)
    chart.add(
        "EC₅₀ refs." if i == 0 else None,
        [(log_ec50, 0), (log_ec50, half), None, (x_lo, half), (log_ec50, half)],
        show_dots=False,
        dots_size=0,
        stroke_style={"width": 3, "dasharray": "18, 10"},
    )

# Asymptote lines (very fine dash: background reference only)
for i, g in enumerate(groups):
    bottom, top = fits[g][0][:2]
    chart.add(
        "Asymptotes (compound color)" if i == 0 else None,
        [(x_lo, top), (x_hi, top), None, (x_lo, bottom), (x_hi, bottom)],
        show_dots=False,
        dots_size=0,
        stroke_style={"width": 2, "dasharray": "4, 8"},
    )

# Error bars: stems and caps
cap = 0.06
for g in groups:
    t = tables[g]
    pts = []
    for x, y, sem in zip(np.log10(t[CONC]), t[RESPONSE], t[SEM].fillna(0), strict=True):
        lo, hi = y - sem, y + sem
        pts.extend([(x, lo), (x, hi), None, (x - cap, lo), (x + cap, lo), None, (x - cap, hi), (x + cap, hi), None])
    chart.add(None, pts, stroke=True, show_dots=False, dots_size=0, stroke_style={"width": 2})

# Save
svg = chart.render(is_unicode=True)
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", dpi=96)
