# anyplot.ai
# errorbar-basic: Basic Error Bar Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const LIGHT = "Light intensity"            # role: x
const HEIGHT = "Mean seedling height (cm)" # role: y
const SD = "Standard deviation (cm)"       # role: error

# Data: mean seedling height under 6 light levels, SD from 20 seedlings each
Random.seed!(42)
df = DataFrame(
    LIGHT => ["50 lux", "100 lux", "200 lux", "400 lux", "800 lux", "1600 lux"],
    HEIGHT => [1.2, 2.8, 4.5, 6.1, 7.3, 7.8],
    SD => [0.35, 0.42, 0.51, 0.68, 0.72, 0.85],
)

# Plot
levels = unique(df[!, LIGHT])
x = [findfirst(isequal(l), levels) for l in df[!, LIGHT]]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "errorbar-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = LIGHT,
    ylabel            = HEIGHT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
    xticks            = (1:length(levels), levels),
)

errorbars!(ax, x, df[!, HEIGHT], df[!, SD];
    color        = IMPRINT_PALETTE[1],
    linewidth    = 2.5,
    whiskerwidth = 12,
)

scatter!(ax, x, df[!, HEIGHT];
    color       = IMPRINT_PALETTE[1],
    markersize  = 14,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
