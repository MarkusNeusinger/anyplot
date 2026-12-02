"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

COLOR_ELASTIC = IMPRINT_PALETTE[0]  # brand green — first series
COLOR_HARDENING = IMPRINT_PALETTE[2]  # blue
COLOR_NECKING = IMPRINT_PALETTE[4]  # matte red — semantic: fracture/failure

# Theme-adaptive chrome
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
OFFSET = 0.002  # strain offset of the yield-point construction (0.2% offset method)

# Columns: set these to your table's column names
STRAIN = "Engineering Strain"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa
REGION = "Region"  # role: extra
SPECIMEN = "Specimen"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Aluminum alloy 6061-T6 tensile test simulation (5 specimens): lower E than steel, no yield plateau
np.random.seed(42)
n_specimens = 5
youngs_modulus = 69_000  # MPa (69 GPa)
yield_stress = 276  # MPa (0.2% offset yield strength)
uts = 310  # MPa (ultimate tensile strength)
uts_strain = 0.08
fracture_strain = 0.12
fracture_stress = 252  # MPa
yield_strain = yield_stress / youngs_modulus

# Shared strain grid across all specimens so seaborn can aggregate by (x, hue)
strain_elastic_ref = np.linspace(0, yield_strain, 40)
strain_hardening_ref = np.linspace(yield_strain, uts_strain, 150)
strain_necking_ref = np.linspace(uts_strain, fracture_strain, 80)
t_hard = (strain_hardening_ref - yield_strain) / (uts_strain - yield_strain)
t_neck = (strain_necking_ref - uts_strain) / (fracture_strain - uts_strain)

strain_all = np.concatenate([strain_elastic_ref, strain_hardening_ref, strain_necking_ref])
stress_all = np.concatenate(
    [
        youngs_modulus * strain_elastic_ref,
        yield_stress + (uts - yield_stress) * (2 * t_hard - t_hard**2),
        uts - (uts - fracture_stress) * t_neck**1.5,
    ]
)
regions = ["Elastic"] * 40 + ["Strain Hardening"] * 150 + ["Necking"] * 80

# Noise grows through the test: nearly deterministic elastic, most variable while necking
noise_scale = np.concatenate([np.full(40, 0.5), np.full(150, 4.0), np.full(80, 8.0)])

specimens = []
for i in range(n_specimens):
    noise = np.random.normal(0, noise_scale)
    specimens.append(pd.DataFrame({STRAIN: strain_all, STRESS: stress_all + noise, REGION: regions, SPECIMEN: i}))
df = pd.concat(specimens, ignore_index=True)

# Plot: reads only df and the constants above
region_order = list(df[REGION].unique())
# Stages take green, blue, matte red (failure); any further region takes the next palette entries
stage_colors = [COLOR_ELASTIC, COLOR_HARDENING, COLOR_NECKING] + IMPRINT_PALETTE[5:]
region_palette = {name: stage_colors[i % len(stage_colors)] for i, name in enumerate(region_order)}

# Mean curve per region, read back from the table for the critical points
mean_curve = df.groupby([REGION, STRAIN], sort=False)[STRESS].mean()
region_mean = [mean_curve[name] for name in region_order]
elastic_mean = region_mean[0]
elastic_strain = elastic_mean.index.to_numpy()
youngs_modulus = (elastic_strain * elastic_mean.to_numpy()).sum() / (elastic_strain**2).sum()
yield_strain = elastic_strain.max()
yield_stress = elastic_mean.iloc[-1]
peak_mean = region_mean[max(len(region_mean) - 2, 0)]  # the stage that ends at the ultimate tensile strength
uts_strain = peak_mean.index.max()
uts = peak_mean.iloc[-1]
fracture_strain = region_mean[-1].index.max()
fracture_stress = region_mean[-1].iloc[-1]
strain_span = fracture_strain

# 0.2% offset line (parallel to the elastic slope, shifted by OFFSET strain)
yield_offset_strain = OFFSET + yield_stress / youngs_modulus
offset_strain = np.linspace(OFFSET, yield_offset_strain + 0.004, 50)
offset_stress_line = youngs_modulus * (offset_strain - OFFSET)

# Plot — canvas 3200 × 1800 px (8 in × 4.5 in @ 400 dpi)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Stress-strain curve coloured by region — seaborn aggregates 5 specimens,
# drawing mean line + ±1 SD band to show material-to-specimen variability
sns.lineplot(
    data=df,
    x=STRAIN,
    y=STRESS,
    hue=REGION,
    hue_order=region_order,
    palette=region_palette,
    linewidth=3.0,
    errorbar=("sd", 1),
    err_style="band",
    err_kws={"alpha": 0.18},
    ax=ax,
    legend=False,
)

# 0.2% offset dashed line
ax.plot(offset_strain, offset_stress_line, linestyle="--", linewidth=1.8, color=INK_MUTED)

# Subtle region shading
for name in region_order:
    x_values = df.loc[df[REGION] == name, STRAIN]
    ax.axvspan(x_values.min(), x_values.max(), alpha=0.05, color=region_palette[name], zorder=0)

# Critical point markers (mean curve positions)
critical = pd.DataFrame(
    {
        STRAIN: [yield_offset_strain, uts_strain, fracture_strain],
        STRESS: [yield_stress, uts, fracture_stress],
        "point": ["Yield Point", "UTS", "Fracture"],
    }
)
point_palette = dict(zip(critical["point"], [COLOR_ELASTIC, COLOR_NECKING, INK], strict=True))
sns.scatterplot(
    data=critical,
    x=STRAIN,
    y=STRESS,
    hue="point",
    palette=point_palette,
    s=200,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    ax=ax,
    zorder=6,
    legend=False,
)

# Annotations for key points and elastic modulus
ax.annotate(
    "Yield Point\n(0.2% offset)",
    xy=(yield_offset_strain, yield_stress),
    xytext=(0.25 * strain_span, 0.645 * uts),
    fontsize=8,
    fontweight="bold",
    color=COLOR_ELASTIC,
    arrowprops={"arrowstyle": "-|>", "color": COLOR_ELASTIC, "lw": 1.2},
    ha="left",
    va="top",
)
ax.annotate(
    f"UTS = {uts:.0f} MPa",
    xy=(uts_strain, uts),
    xytext=(0.75 * strain_span, uts * 1.07),
    fontsize=8,
    fontweight="bold",
    color=COLOR_NECKING,
    arrowprops={"arrowstyle": "-|>", "color": COLOR_NECKING, "lw": 1.2},
    ha="left",
    va="bottom",
)
ax.annotate(
    "Fracture",
    xy=(fracture_strain, fracture_stress),
    xytext=(0.75 * strain_span, 0.63 * uts),
    fontsize=8,
    fontweight="bold",
    color=INK,
    arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.2},
    ha="left",
    va="top",
)
ax.annotate(
    f"E = {youngs_modulus / 1000:.0f} GPa",
    xy=(yield_strain * 0.5, youngs_modulus * yield_strain * 0.5),
    xytext=(0.32 * strain_span, 0.17 * uts),
    fontsize=8,
    fontstyle="italic",
    color=COLOR_ELASTIC,
    arrowprops={"arrowstyle": "-|>", "color": COLOR_ELASTIC, "lw": 1.0},
    ha="left",
    va="center",
)

# Inline region labels — the elastic label sits high in the narrow elastic zone, clear of the modulus annotation
label_y = [0.62 * uts, 0.40 * uts, 0.50 * uts] + [0.50 * uts] * len(region_order)
for i, (name, y_pos) in enumerate(zip(region_order, label_y, strict=False)):
    x_values = df.loc[df[REGION] == name, STRAIN]
    # The elastic zone is too narrow for its label: it starts just right of the offset line instead
    narrow = i == 0
    ax.text(
        x_values.max() * 1.45 if narrow else (x_values.min() + x_values.max()) / 2,
        y_pos,
        name.replace(" ", "\n") if " " in name else name,
        fontsize=8,
        color=region_palette[name],
        ha="left" if narrow else "center",
        va="center",
        fontstyle="italic",
    )

# Spine and grid styling
sns.despine(ax=ax)
ax.xaxis.grid(False)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_xlabel(STRAIN, fontsize=10, color=INK)
ax.set_ylabel(STRESS, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(-0.04 * strain_span, 1.25 * strain_span)
ax.set_ylim(-0.03 * uts, 1.21 * uts)

# Title with length-based font scaling (67-char baseline for seaborn = 12pt)
title = "6061-T6 Aluminum · line-stress-strain · python · seaborn · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

# Manual legend (three regions + offset line)
legend_handles = [Line2D([0], [0], color=region_palette[name], linewidth=3.0, label=name) for name in region_order]
legend_handles.append(Line2D([0], [0], color=INK_MUTED, linewidth=1.8, linestyle="--", label="0.2% Offset Line"))
ax.legend(
    handles=legend_handles, fontsize=8, loc="lower right", framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)

# Save — no bbox_inches to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
