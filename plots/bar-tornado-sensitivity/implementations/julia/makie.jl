# anyplot.ai
# bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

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

# Imprint palette — scenario colors carry no good/bad meaning: low input is not a loss
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const COLOR_HIGH = IMPRINT_PALETTE[1]  # Imprint position 1
const COLOR_LOW  = IMPRINT_PALETTE[2]  # Imprint position 2

# Columns: set these to your table's column names
const PARAMETER  = "Parameter"                      # role: parameter
const LOW_VALUE  = "Low-input NPV (millions USD)"   # role: low_value
const HIGH_VALUE = "High-input NPV (millions USD)"  # role: high_value
const BASE_VALUE = "Base-case NPV (millions USD)"   # role: base_value

# Data: replace this block with your own table, for example df = CSV.read("sensitivity.csv", DataFrame)
# NPV sensitivity analysis — capital investment project, values in millions USD
Random.seed!(42)
df = DataFrame(
    PARAMETER => [
        "Discount Rate", "Revenue Growth", "Operating Costs", "Terminal Value Multiple",
        "Market Share", "Tax Rate", "Capex Intensity", "Working Capital", "Inflation Rate",
    ],
    LOW_VALUE  => [155.0,  95.0, 142.0, 102.0, 104.0, 135.0, 131.0, 126.0, 123.0],
    HIGH_VALUE => [ 87.0, 148.0,  99.0, 141.0, 138.0, 109.0, 112.0, 114.0, 116.0],
    BASE_VALUE => fill(120.0, 9),
)

# Plot: reads only df and the constants above
base_npv = first(skipmissing(df[!, BASE_VALUE]))

# Sort ascending by sensitivity range — widest bar plots at top (highest y index)
ranges = abs.(df[!, HIGH_VALUE] .- df[!, LOW_VALUE])
order  = sortperm(ranges)
n      = nrow(df)
params = df[!, PARAMETER][order]
lows   = df[!, LOW_VALUE][order]
highs  = df[!, HIGH_VALUE][order]

low_deltas  = coalesce.(lows  .- base_npv, NaN)
high_deltas = coalesce.(highs .- base_npv, NaN)

# X-axis limits with padding for bar-end labels
x_min  = min(minimum(skipmissing(lows)), minimum(skipmissing(highs)))
x_max  = max(maximum(skipmissing(lows)), maximum(skipmissing(highs)))
x_span = x_max - x_min
x_pad  = 0.147 * x_span  # room for the bar-end labels
x_gap  = 0.03 * x_span   # distance between a bar tip and its label

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str = "NPV Sensitivity Analysis · bar-tornado-sensitivity · julia · makie · anyplot.ai"
title_fs  = round(Int, 20 * 67 / length(title_str))

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fs,
    titlefont          = :bold,
    titlecolor         = INK,
    xlabel             = "Net Present Value (millions USD)",
    xlabelcolor        = INK,
    xlabelsize         = 14,
    xticklabelsize     = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelsize     = 14,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Tornado bars — low and high input scenarios
barplot!(ax, 1:n, low_deltas;
    direction   = :x,
    offset      = base_npv,
    color       = COLOR_LOW,
    strokewidth = 0,
)
barplot!(ax, 1:n, high_deltas;
    direction   = :x,
    offset      = base_npv,
    color       = COLOR_HIGH,
    strokewidth = 0,
)

# Reference line at base case NPV
vlines!(ax, base_npv; color = INK, linewidth = 2.0, linestyle = :dash)

# Y-axis parameter labels and limits
ax.yticks = (1:n, params)
ylims!(ax, 0.3, Float64(n) + 1.2)
xlims!(ax, x_min - x_pad, x_max + x_pad)

# Reference line annotation
text!(ax, [Point2f(base_npv + x_gap, n + 0.85)];
    text     = ["Base: \$$(round(Int, base_npv))M"],
    color    = INK,
    fontsize = 14,
    align    = (:left, :center),
)

# Bar-end value labels — one label per bar tip showing the resulting NPV
for i in 1:n
    xl = coalesce(lows[i], NaN)
    isnan(xl) && continue
    text!(ax, [Point2f(xl + (xl > base_npv ? x_gap : -x_gap), Float64(i))];
        text     = ["$(round(Int, xl))"],
        color    = INK,
        fontsize = 14,
        align    = (xl > base_npv ? :left : :right, :center),
    )
    xh = coalesce(highs[i], NaN)
    isnan(xh) && continue
    text!(ax, [Point2f(xh + (xh > base_npv ? x_gap : -x_gap), Float64(i))];
        text     = ["$(round(Int, xh))"],
        color    = INK,
        fontsize = 14,
        align    = (xh > base_npv ? :left : :right, :center),
    )
end

# Legend — framevisible=false per style guide (no legend box borders)
elem_high = PolyElement(color = COLOR_HIGH, strokecolor = :transparent)
elem_low  = PolyElement(color = COLOR_LOW,  strokecolor = :transparent)
Legend(
    fig[1, 2],
    [elem_high, elem_low],
    ["High Input Scenario", "Low Input Scenario"];
    framevisible    = false,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK_SOFT,
    labelsize       = 13,
    rowgap          = 8,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
