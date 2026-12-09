# anyplot.ai
# area-stacked-percent: 100% Stacked Area Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random


# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Columns ----------------------------------------------------------------
const QUARTER  = "Quarter"        # role: time
const PRODUCT  = "Product Line"   # role: category
const REVENUE  = "Revenue"        # role: value

# Data
# Quarterly revenue mix for a software vendor, shifting from perpetual
# licenses/hardware toward subscription + support over three years.
Random.seed!(42)
n_quarters   = 16
quarter_lbls = ["Q$(((i - 1) % 4) + 1) $(2021 + div(i - 1, 4))" for i in 1:n_quarters]
categories   = ["Subscription", "Support", "Services", "Hardware", "License"]

progress = range(0.0, 1.0, length = n_quarters)

subscription = 18.0 .+ 34.0 .* progress .^ 1.3 .+ randn(n_quarters) .* 1.5
support      = 16.0 .+ 3.0  .* progress          .+ randn(n_quarters) .* 1.2
services     = 14.0 .+ 4.0  .* progress          .+ randn(n_quarters) .* 1.3
hardware     = 20.0 .- 6.0  .* progress          .+ randn(n_quarters) .* 1.4
license      = 34.0 .- 24.0 .* progress .^ 1.2   .+ randn(n_quarters) .* 1.5

revenue = clamp.(hcat(subscription, support, services, hardware, license), 1.0, Inf)

df = DataFrame(
    QUARTER => repeat(quarter_lbls, length(categories)),
    PRODUCT => repeat(categories; inner = n_quarters),
    REVENUE => vec(revenue),
)

# Plot
quarters = unique(df[!, QUARTER])
groups   = unique(df[!, PRODUCT])
n_q      = length(quarters)
x        = 1:n_q

# Revenue per quarter (rows) and product (columns); gaps draw as NaN
table = zeros(Float64, n_q, length(groups))
for (k, g) in enumerate(groups)
    rows = df[df[!, PRODUCT] .== g, :]
    table[:, k] = coalesce.(rows[!, REVENUE], NaN)
end
percentages = table ./ sum(table, dims = 2) .* 100.0
cum_share   = cumsum(percentages, dims = 2)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title               = "area-stacked-percent · julia · makie · anyplot.ai",
    titlesize           = 22,
    titlecolor          = INK,
    xlabel              = QUARTER,
    ylabel              = "Share of Revenue",
    xlabelsize          = 16,
    ylabelsize          = 16,
    xlabelcolor         = INK,
    ylabelcolor         = INK,
    xticklabelsize      = 13,
    yticklabelsize      = 13,
    xticklabelcolor     = INK_SOFT,
    yticklabelcolor     = INK_SOFT,
    xtickcolor          = INK_SOFT,
    ytickcolor          = INK_SOFT,
    leftspinecolor      = INK_SOFT,
    bottomspinecolor    = INK_SOFT,
    topspinevisible     = false,
    rightspinevisible   = false,
    backgroundcolor     = PAGE_BG,
    xticks              = (1:2:n_q, quarters[1:2:end]),
    xticklabelrotation  = pi / 6,
    yticks              = 0:20:100,
    ytickformat         = ys -> ["$(round(Int, y))%" for y in ys],
    xgridvisible        = false,
    ygridcolor          = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

xlims!(ax, first(x), last(x))
ylims!(ax, 0, 100)

for k in eachindex(groups)
    lower_k = k == 1 ? zeros(n_q) : cum_share[:, k - 1]
    upper_k = cum_share[:, k]
    band!(ax, x, lower_k, upper_k; color = IMPRINT_PALETTE[k], label = groups[k])
    lines!(ax, x, upper_k; color = PAGE_BG, linewidth = 1.5)
end

Legend(
    fig[1, 2], ax, PRODUCT;
    labelsize       = 13,
    labelcolor      = INK_SOFT,
    titlesize       = 14,
    titlecolor      = INK,
    framevisible    = false,
    backgroundcolor = PAGE_BG,
)

colsize!(fig.layout, 1, Relative(0.85))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
