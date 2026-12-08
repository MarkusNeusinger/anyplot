# anyplot.ai
# area-stacked: Stacked Area Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-17

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names ---------------------------
const MONTH    = "Month"                  # role: x
const CATEGORY = "Product category"       # role: category
const REVENUE  = "Revenue (USD thousands)" # role: y

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
# Monthly revenue ($ thousands) by product category, two years — largest series first
Random.seed!(42)
n_months = 24
t = 1:n_months

electronics = 42 .+ 0.9 .* t .+ 4 .* sin.(t ./ 3) .+ randn(n_months) .* 3
home_goods  = 26 .+ 0.4 .* t .+ 3 .* sin.(t ./ 4 .+ 1) .+ randn(n_months) .* 2.5
apparel     = 18 .+ 0.15 .* t .+ 5 .* sin.(t ./ 6 .+ 2) .+ randn(n_months) .* 2
sporting    = 10 .+ 0.25 .* t .+ 2 .* sin.(t ./ 5) .+ randn(n_months) .* 1.5

df = DataFrame(
    MONTH    => repeat(Date(2024, 1, 1) .+ Month.(0:n_months-1), 4),
    CATEGORY => repeat(["Electronics", "Home Goods", "Apparel", "Sporting Goods"]; inner = n_months),
    REVENUE  => vcat(max.(electronics, 5), max.(home_goods, 4), max.(apparel, 3), max.(sporting, 2)),
)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

# Months become positions 1..n; every third month gets a tick label
dates  = sort(collect(skipmissing(unique(df[!, MONTH]))))
x      = 1:length(dates)
groups = collect(skipmissing(unique(df[!, CATEGORY])))
tick_at = 1:3:length(dates)

ax = Axis(
    fig[1, 1];
    title               = "area-stacked · julia · makie · anyplot.ai",
    titlesize           = 32,
    titlecolor          = INK,
    xlabel              = MONTH,
    ylabel              = REVENUE,
    xlabelsize          = 18,
    ylabelsize          = 18,
    xlabelcolor         = INK,
    ylabelcolor         = INK,
    xticklabelsize      = 14,
    yticklabelsize      = 14,
    xticklabelcolor     = INK_SOFT,
    yticklabelcolor     = INK_SOFT,
    xtickcolor          = INK_SOFT,
    ytickcolor          = INK_SOFT,
    backgroundcolor     = PAGE_BG,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinecolor      = INK_SOFT,
    bottomspinecolor    = INK_SOFT,
    xgridvisible        = false,
    ygridcolor          = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks              = (collect(tick_at), Dates.format.(dates[tick_at], "u yyyy")),
    xticklabelrotation  = pi / 6,
)

# Stack: each layer starts where the one below ends
lower = zeros(length(dates))
tops = Vector{Vector{Float64}}()
for (i, g) in enumerate(groups)
    in_group = coalesce.(df[!, CATEGORY] .== g, false)
    layer = [sum(skipmissing(df[in_group .& coalesce.(df[!, MONTH] .== d, false), REVENUE])) for d in dates]
    upper = lower .+ layer
    poly!(ax, Point2f.(vcat(x, reverse(x)), vcat(upper, reverse(lower)));
          color = (IMPRINT_PALETTE[i], 0.85), strokewidth = 0)
    push!(tops, upper)
    global lower = upper
end
for (i, upper) in enumerate(tops)
    lines!(ax, x, upper; color = IMPRINT_PALETTE[i], linewidth = 2.5)
end

ylims!(ax, 0, maximum(skipmissing(lower)) * 1.15)
xlims!(ax, first(x), last(x))

legend_elements = [PolyElement(color = (IMPRINT_PALETTE[i], 0.85)) for i in eachindex(groups)]
axislegend(ax, legend_elements, groups; position = :lt, labelcolor = INK_SOFT,
           labelsize = 16, framevisible = false)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
