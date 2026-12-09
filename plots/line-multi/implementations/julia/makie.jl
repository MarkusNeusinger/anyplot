# anyplot.ai
# line-multi: Multi-Line Comparison Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-05

using CairoMakie
using Colors
using DataFrames
using Random

Random.seed!(42)

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MONTH = "Month"                       # role: x
const REVENUE = "Revenue index (base 100)"  # role: y
const PRODUCT_LINE = "Product line"         # role: series

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
# Indexed revenue (base = 100) for 4 product lines over 36 months, each
# following a random walk with its own drift so the lines diverge visibly.
Random.seed!(42)
n_months = 36
names = ["Core Platform", "Mobile App", "Analytics Suite", "API Services"]
drifts = [0.35, 1.15, -0.25, 0.75]
vols = [1.6, 2.4, 2.0, 2.8]
walks = map(zip(drifts, vols)) do (drift, vol)
    steps = drift .+ vol .* randn(n_months)
    100.0 .+ cumsum(steps) .- steps[1]
end
df = DataFrame(
    MONTH => repeat(1:n_months, length(names)),
    PRODUCT_LINE => repeat(names; inner = n_months),
    REVENUE => reduce(vcat, walks),
)

# Plot: reads only df and the constants above
series_names = unique(df[!, PRODUCT_LINE])
last_month = maximum(skipmissing(df[!, MONTH]))
end_values = [last(df[df[!, PRODUCT_LINE] .== s, REVENUE]) for s in series_names]

# Headline series: the largest cumulative % change gets a bolder line and a
# callout so the chart guides the eye instead of reading as four
# equally-weighted lines.
pct_change = end_values .- 100.0
headline = argmax(pct_change)

title_str = "line-multi · julia · makie · anyplot.ai"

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

for (i, name) in enumerate(series_names)
    rows = df[df[!, PRODUCT_LINE] .== name, :]
    lines!(ax, rows[!, MONTH], rows[!, REVENUE]; color = IMPRINT_PALETTE[i], label = name,
        linewidth = i == headline ? 4.5 : 2.5)
end

text!(ax, last_month, end_values[headline];
    text     = "$(series_names[headline]) $(pct_change[headline] >= 0 ? "+" : "")$(round(Int, pct_change[headline]))%",
    color    = IMPRINT_PALETTE[headline],
    fontsize = 13,
    align    = (:right, :bottom),
    offset   = (-6, 8),
)

axislegend(ax; position = :lt, framevisible = true, backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT, labelcolor = INK_SOFT, labelsize = 12, patchsize = (20, 12))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
