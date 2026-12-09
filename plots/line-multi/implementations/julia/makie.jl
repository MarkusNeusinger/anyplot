# anyplot.ai
# line-multi: Multi-Line Comparison Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MONTH = "Month"                          # role: x
const PRODUCT_LINE = "Product line"            # role: series
const REVENUE = "Revenue index (base 100)"     # role: y

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
Random.seed!(42)
# Indexed revenue (base = 100) for 4 product lines over 36 months, each
# following a random walk with its own drift so the lines diverge visibly.
n_months = 36
product_lines = ["Core Platform", "Mobile App", "Analytics Suite", "API Services"]
drifts = [0.35, 1.15, -0.25, 0.75]
vols = [1.6, 2.4, 2.0, 2.8]

index_values = Float64[]
for (drift, vol) in zip(drifts, vols)
    steps = drift .+ vol .* randn(n_months)
    append!(index_values, 100.0 .+ cumsum(steps) .- steps[1])
end
df = DataFrame(
    MONTH => repeat(1:n_months, length(product_lines)),
    PRODUCT_LINE => repeat(product_lines; inner = n_months),
    REVENUE => index_values,
)

# Plot: reads only df and the constants above
title_str = "line-multi · julia · makie · anyplot.ai"

groups = unique(df[!, PRODUCT_LINE])
months = sort(unique(df[!, MONTH]))
revenue = reduce(hcat, [
    let rows = df[df[!, PRODUCT_LINE] .== g, :], lookup = Dict(zip(rows[!, MONTH], coalesce.(rows[!, REVENUE], NaN)))
        [get(lookup, m, NaN) for m in months]
    end for g in groups
])
first_value = [revenue[findfirst(isfinite, revenue[:, j]), j] for j in axes(revenue, 2)]
last_idx = [findlast(isfinite, revenue[:, j]) for j in axes(revenue, 2)]
last_value = [revenue[last_idx[j], j] for j in axes(revenue, 2)]
series_colors = IMPRINT_PALETTE[1:length(groups)]

# Headline series: the largest cumulative % change gets a bolder line and a
# callout so the chart guides the eye instead of reading as equally-weighted lines.
pct_change = (last_value ./ first_value .- 1) .* 100
headline = argmax(pct_change)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = MONTH,
    ylabel             = REVENUE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yticks             = LinearTicks(9),
)

series!(ax, months, revenue'; color = series_colors, labels = groups, linewidth = 2.5)

# Overlay the headline series with a bolder line + endpoint callout.
lines!(ax, months, revenue[:, headline]; color = series_colors[headline], linewidth = 4.5)
text!(ax, months[last_idx[headline]], last_value[headline];
    text     = "$(groups[headline]) $(pct_change[headline] >= 0 ? "+" : "")$(round(Int, pct_change[headline]))%",
    color    = series_colors[headline],
    fontsize = 13,
    align    = (:right, :bottom),
    offset   = (-6, 8),
)

axislegend(ax; position = :lt, framevisible = true, backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT, labelcolor = INK_SOFT, labelsize = 12, patchsize = (20, 12))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
