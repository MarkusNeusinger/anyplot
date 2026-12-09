# anyplot.ai
# titration-curve: Acid-Base Titration Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-24

using CairoMakie
using Colors
using DataFrames
using Random

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Columns: set these to your table's column names
const VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
const PH     = "pH"                         # role: ph

# Data: 25 mL of 0.1 M HCl titrated with 0.1 M NaOH; replace with your own table
Random.seed!(42)
c_acid, v_acid, c_base = 0.1, 25.0, 0.1
v_eq = c_acid * v_acid / c_base
volumes = collect(range(0.0, 2 * v_eq; length = 200))
ph = clamp.([
    v < v_eq - 1e-4 ? -log10((v_eq - v) * c_base / (v_acid + v)) :
    v > v_eq + 1e-4 ? 14.0 + log10((v - v_eq) * c_base / (v_acid + v)) :
    7.0
    for v in volumes
], 0.0, 14.0)
df = DataFrame(VOLUME => volumes, PH => ph)

# Plot: reads only df and the constants above
vol = coalesce.(df[!, VOLUME], NaN)
phs = coalesce.(df[!, PH], NaN)
n = length(vol)
dph = [(phs[min(i + 1, n)] - phs[max(i - 1, 1)]) / (vol[min(i + 1, n)] - vol[max(i - 1, 1)]) for i in 1:n]
x_min, x_max = extrema(filter(isfinite, vol))
dph_max = maximum(filter(isfinite, dph))
eq_idx = argmax(replace(dph, NaN => -Inf))
eq_volume = vol[eq_idx]
eq_ph = sum(extrema(filter(isfinite, phs))) / 2  # midpoint of the jump
zone = 0.04 * (x_max - x_min)
dph_label = "dpH/dV (pH·mL⁻¹)"

# Title with length-aware fontsize
title_str = "HCl/NaOH Titration · titration-curve · julia · makie · anyplot.ai"
titlesize = max(16, round(Int, 20.0 * min(1.0, 67.0 / length(title_str))))

# Figure — extra right padding gives the secondary y-axis label room
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (10, 35, 10, 10),
)

# Primary axis (pH)
ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = titlesize,
    titlecolor         = INK,
    xlabel             = VOLUME,
    ylabel             = PH,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12f0),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Secondary axis (dpH/dV derivative, right side)
ax2 = Axis(
    fig[1, 1];
    yaxisposition      = :right,
    ylabel             = dph_label,
    ylabelsize         = 12,
    ylabelcolor        = IMPRINT_PALETTE[2],
    yticklabelsize     = 12,
    yticklabelcolor    = IMPRINT_PALETTE[2],
    ytickcolor         = IMPRINT_PALETTE[2],
    rightspinecolor    = IMPRINT_PALETTE[2],
    backgroundcolor    = :transparent,
    topspinevisible    = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xticklabelsvisible = false,
    xticksvisible      = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

linkxaxes!(ax, ax2)
xlims!(ax, x_min, x_max)
ylims!(ax, 0, 14)
ylims!(ax2, -0.1 * dph_max, 1.1 * dph_max)

# Rapid transition zone highlight (±2 mL around equivalence point)
poly!(
    ax,
    [Point2f(eq_volume - zone, 0), Point2f(eq_volume + zone, 0), Point2f(eq_volume + zone, 14), Point2f(eq_volume - zone, 14)];
    color       = (IMPRINT_PALETTE[6], 0.15),
    strokewidth = 0,
)

# pH=7 reference line — marks neutral point at strong acid/base equivalence
hlines!(ax, [7.0];
    color     = (INK_MUTED, 0.5),
    linewidth = 1.0,
    linestyle = :dot,
)

# pH titration curve
ph_line = lines!(ax, vol, phs;
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.0,
)

# Equivalence point vertical dashed line
vlines!(ax, [eq_volume];
    color     = (INK_MUTED, 0.75),
    linewidth = 1.5,
    linestyle = :dash,
)

# Equivalence point annotation
text!(ax, "Equivalence point\n(V = $(round(Int, eq_volume)) mL, pH = $(round(Int, eq_ph)))";
    position = Point2f(eq_volume + 1.5, 4.5),
    fontsize  = 12,
    color     = INK_SOFT,
    align     = (:left, :center),
)

# Derivative curve on secondary axis
deriv_line = lines!(ax2, vol, dph;
    color     = IMPRINT_PALETTE[2],
    linewidth = 2.0,
    linestyle = :dash,
)

# Legend
poly_elem = PolyElement(color = (IMPRINT_PALETTE[6], 0.15), strokewidth = 0)

Legend(
    fig[1, 1],
    [ph_line, deriv_line, poly_elem],
    ["pH curve", "dpH/dV (derivative)", "Transition zone"];
    tellheight      = false,
    tellwidth       = false,
    halign          = :left,
    valign          = :top,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 12,
    padding         = (10, 10, 10, 10),
    rowgap          = 4,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
