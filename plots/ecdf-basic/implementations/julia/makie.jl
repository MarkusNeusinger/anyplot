# anyplot.ai
# ecdf-basic: Basic ECDF Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-25

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette (position 1 is the first categorical series)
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
const LOAD_TIME = "Page Load Time (seconds)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("loads.csv", DataFrame)
Random.seed!(42)
df = DataFrame(LOAD_TIME => randn(200) .* 0.45 .+ 1.6)

# Plot: reads only df and the constants above
sorted = sort(collect(skipmissing(df[!, LOAD_TIME])))
n = length(sorted)
pad = 0.06 * (sorted[end] - sorted[1])
xs = vcat(sorted[1] - pad, sorted[1], sorted, sorted[end] + pad)
ys = vcat(0.0, 0.0, collect(1:n) ./ n, 1.0)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "ecdf-basic · julia · makie · anyplot.ai",
    titlesize          = 24,
    titlecolor         = INK,
    xlabel             = LOAD_TIME,
    ylabel             = "Cumulative Proportion",
    xlabelsize         = 20,
    ylabelsize         = 20,
    xticklabelsize     = 16,
    yticklabelsize     = 16,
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
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    yticks             = 0.0:0.2:1.0,
)

stairs!(ax, xs, ys;
    step      = :post,
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.5,
)

ylims!(ax, 0, 1)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
