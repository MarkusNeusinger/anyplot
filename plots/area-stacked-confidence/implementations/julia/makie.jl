# anyplot.ai
# area-stacked-confidence: Stacked Area Chart with Confidence Bands
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-26

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — first series is ALWAYS #009E73
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const QUARTER  = "Fiscal quarter"                 # role: x
const PRODUCT  = "Product line"                   # role: category
const REVENUE  = "Revenue (USD M, cumulative)"    # role: y
const LOWER    = "Lower 90% bound (USD M)"        # role: y_lower
const UPPER    = "Upper 90% bound (USD M)"        # role: y_upper

# Data: quarterly revenue forecast by product line with a 90% prediction interval;
# replace this block with your own table, for example df = CSV.read("forecast.csv", DataFrame)
Random.seed!(42)
n_quarters = 24
product_lines = ["Core Platform", "Cloud Services", "Emerging Markets"]
base_revenue = [18.0, 9.0, 5.0]     # starting quarterly revenue ($M)
trend        = [0.55, 0.65, 0.35]   # quarterly growth ($M)
noise_scale  = [0.9, 0.8, 0.6]
pi_base      = [0.6, 0.7, 0.9]      # starting half-width of the interval ($M)
pi_growth    = [0.22, 0.30, 0.42]   # interval widening rate with forecast horizon

steps = collect(0:(n_quarters - 1))
revenue = reduce(hcat, [base_revenue[i] .+ trend[i] .* steps .+ noise_scale[i] .* randn(n_quarters) for i in 1:3])
half_width = reduce(hcat, [pi_base[i] .+ pi_growth[i] .* sqrt.(steps) for i in 1:3])
stacked = cumsum(revenue, dims = 2)
labels = ["Q$(mod1(q, 4))'$(24 + div(q - 1, 4))" for q in 1:n_quarters]

df = DataFrame(
    QUARTER => repeat(labels, 3),
    PRODUCT => repeat(product_lines; inner = n_quarters),
    REVENUE => vec(stacked),
    LOWER   => vec(stacked .- half_width),
    UPPER   => vec(stacked .+ half_width),
)

# Plot: reads only df and the constants above
quarters = unique(df[!, QUARTER])
products = unique(df[!, PRODUCT])
x = collect(1:length(quarters))
edge  = reduce(hcat, [coalesce.(df[coalesce.(df[!, PRODUCT] .== p, false), REVENUE], NaN) for p in products])
lower = reduce(hcat, [coalesce.(df[coalesce.(df[!, PRODUCT] .== p, false), LOWER], NaN) for p in products])
upper = reduce(hcat, [coalesce.(df[coalesce.(df[!, PRODUCT] .== p, false), UPPER], NaN) for p in products])
baseline = hcat(zeros(length(x)), edge[:, 1:(end - 1)])
tick_idx = 1:4:length(x)
total_half_width = vec(sum((upper .- lower) ./ 2, dims = 2))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "area-stacked-confidence · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    ylabel             = REVENUE,
    ylabelsize         = 14,
    ylabelcolor        = INK,
    yticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (x[tick_idx], quarters[tick_idx]),
)
hidexdecorations!(ax; grid = false, minorgrid = false)

# Opaque stacked layers, then semi-transparent 90% bands on each stacked edge,
# then the central edge lines on top.
for i in eachindex(products)
    band!(ax, x, baseline[:, i], edge[:, i]; color = (IMPRINT_PALETTE[i], 0.85))
end
for i in eachindex(products)
    band!(ax, x, lower[:, i], upper[:, i]; color = (IMPRINT_PALETTE[i], 0.35))
end
for i in eachindex(products)
    lines!(ax, x, edge[:, i]; color = IMPRINT_PALETTE[i], linewidth = 2.5)
end

Legend(
    fig[1, 2],
    vcat(
        [PolyElement(color = (IMPRINT_PALETTE[i], 0.85)) for i in eachindex(products)],
        [PolyElement(color = (INK_SOFT, 0.35))],
    ),
    vcat(products, ["90% prediction interval"]);
    framevisible    = false,
    labelcolor      = INK,
    labelsize       = 14,
    backgroundcolor = PAGE_BG,
)

# Linked lower panel: the combined interval half-width, which makes the widening
# of the bands the explicit message of the chart.
ax2 = Axis(
    fig[2, 1];
    xlabel             = QUARTER,
    ylabel             = "Combined 90% PI\nhalf-width (\$M)",
    xlabelsize         = 14,
    ylabelsize         = 12,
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
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (x[tick_idx], quarters[tick_idx]),
)
band!(ax2, x, zeros(length(x)), total_half_width; color = (INK_SOFT, 0.35))
lines!(ax2, x, total_half_width; color = INK_SOFT, linewidth = 2.5)
finite_width = filter(!isnan, total_half_width)
ylims!(ax2, 0, maximum(finite_width) * 1.25)
text!(
    ax2, x[end], finite_width[end] * 1.06;
    text     = "±$(round(finite_width[end], digits = 1)) \$M by $(quarters[end])",
    align    = (:right, :bottom),
    color    = INK,
    fontsize = 14,
)
linkxaxes!(ax, ax2)
colsize!(fig.layout, 1, Relative(0.8))
rowsize!(fig.layout, 1, Auto(3))
rowsize!(fig.layout, 2, Auto(1))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
