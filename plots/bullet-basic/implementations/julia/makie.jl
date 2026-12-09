# anyplot.ai
# bullet-basic: Basic Bullet Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-27

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND       = colorant"#009E73"  # Imprint palette position 1

# Grayscale background bands (theme-adaptive; spec requires grayscale shading)
const BAND_POOR = THEME == "light" ? RGBAf(0.67, 0.66, 0.64, 1.0) : RGBAf(0.22, 0.22, 0.21, 1.0)
const BAND_SAT  = THEME == "light" ? RGBAf(0.78, 0.77, 0.75, 1.0) : RGBAf(0.30, 0.30, 0.29, 1.0)
const BAND_GOOD = THEME == "light" ? RGBAf(0.88, 0.87, 0.85, 1.0) : RGBAf(0.38, 0.38, 0.37, 1.0)
const BANDS     = [BAND_POOR, BAND_SAT, BAND_GOOD]
const GRID_CLR  = THEME == "light" ?
    RGBAf(26 / 255, 26 / 255, 23 / 255, 0.12) :
    RGBAf(240 / 255, 239 / 255, 232 / 255, 0.12)

# Columns: set these to your table's column names
const METRIC  = "Metric"          # role: label
const ACTUAL  = "Actual (%)"      # role: actual
const TARGET  = "Target (%)"      # role: target
const RANGES  = ["Poor up to (%)", "Satisfactory up to (%)", "Good up to (%)"]  # role: range_

# Data: replace this block with your own table, for example df = CSV.read("kpis.csv", DataFrame)
df = DataFrame([
    METRIC => ["Q1 Revenue", "Customer Satisfaction", "Project Completion", "Code Quality", "Cost Efficiency"],
    ACTUAL => [82, 78, 68, 91, 38],  # Cost Efficiency at 38 exercises the poor zone (<50)
    TARGET => [90, 85, 75, 88, 55],
    RANGES[1] => fill(50, 5),
    RANGES[2] => fill(75, 5),
    RANGES[3] => fill(100, 5),
])

# Plot: reads only df and the constants above
rows       = dropmissing(df, [METRIC, ACTUAL, TARGET])
n          = nrow(rows)
range_cols = RANGES
limits    = [Float64(first(skipmissing(df[!, c]))) for c in range_cols]
axis_max   = maximum(limits)
lo, mid, hi = (string(round(Int, v)) for v in limits)

title_str  = "Quarterly KPI Dashboard · bullet-basic · julia · makie · anyplot.ai"
title_size = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 20

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    xlabel            = "Score (%)",
    xlabelsize        = 14,
    xlabelcolor       = INK,
    xticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    yticklabelsize    = 12,
    yticklabelcolor   = INK_SOFT,
    yticksvisible     = false,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = GRID_CLR,
    ygridvisible      = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
)

band_h = 0.60
bar_h  = 0.28

for i in 1:n
    y      = Float64(i)
    actual = Float64(rows[i, ACTUAL])
    target = Float64(rows[i, TARGET])

    lower = 0.0
    for (upper, color) in zip([Float64(coalesce(rows[i, c], limits[j])) for (j, c) in enumerate(range_cols)], BANDS)
        poly!(ax, Rect2f(lower, y - band_h / 2, upper - lower, band_h); color = color, strokewidth = 0)
        lower = upper
    end

    poly!(ax, Rect2f(0.0, y - bar_h / 2, actual, bar_h); color = BRAND, strokewidth = 0)

    lines!(ax, [target, target], [y - band_h / 2 - 0.05, y + band_h / 2 + 0.05];
           color = INK, linewidth = 4.0)

    text!(ax, actual + axis_max * 0.015, y;
          text     = "$(round(Int, actual))%",
          color    = INK,
          fontsize = 13,
          align    = (:left, :center))
end

ax.yticks = (Float64.(1:n), String.(rows[!, METRIC]))
ax.xticks = collect(0:(round(Int, axis_max) ÷ 4):round(Int, axis_max))
xlims!(ax, -axis_max * 0.02, axis_max * 1.06)
ylims!(ax, 0.3, Float64(n) + 0.7)

Legend(
    fig[1, 2],
    [PolyElement(color = BAND_GOOD, strokewidth = 0),
     PolyElement(color = BAND_SAT,  strokewidth = 0),
     PolyElement(color = BAND_POOR, strokewidth = 0),
     PolyElement(color = BRAND,     strokewidth = 0),
     LineElement(color = INK, linewidth = 4.0)],
    ["Good (≥$(mid)%)", "Satisfactory ($(lo)–$(mid)%)", "Poor (<$(lo)%)", "Actual", "Target"];
    backgroundcolor = ELEVATED_BG,
    framevisible    = false,
    labelcolor      = INK_SOFT,
    labelsize       = 11,
    padding         = (8, 8, 8, 8),
)

colsize!(fig.layout, 2, Relative(0.13))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
