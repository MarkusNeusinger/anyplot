# anyplot.ai
# scatter-marginal: Scatter Plot with Marginal Distributions
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const DIAMETER = "Trunk Diameter (cm)"  # role: x
const HEIGHT   = "Tree Height (m)"      # role: y

# Data: replace this block with your own table, for example df = CSV.read("trees.csv", DataFrame)
# Forestry measurements: trunk diameter (right-skewed, small trees are common,
# large ones rarer) and the resulting tree height, correlated with diameter.
Random.seed!(42)
n = 400
diameter = 28.0 .* exp.(0.28 .* randn(n))
df = DataFrame(DIAMETER => diameter, HEIGHT => 4.5 .+ 0.55 .* diameter .+ 2.2 .* randn(n))

# Plot: reads only df and the constants above
rows = dropmissing(df, [DIAMETER, HEIGHT])
title_str = "scatter-marginal · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

main_ax = Axis(
    fig[3, 1];
    xlabel            = DIAMETER,
    ylabel            = HEIGHT,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

top_ax = Axis(
    fig[2, 1];
    backgroundcolor = PAGE_BG,
)

right_ax = Axis(
    fig[3, 2];
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1:2], title_str;
    fontsize = 20, color = INK, font = :bold,
)

linkxaxes!(main_ax, top_ax)
linkyaxes!(main_ax, right_ax)

rowsize!(fig.layout, 1, Fixed(36))
rowsize!(fig.layout, 2, Relative(0.22))
colsize!(fig.layout, 2, Relative(0.22))
rowgap!(fig.layout, 8)
colgap!(fig.layout, 8)

scatter!(
    main_ax, rows[!, DIAMETER], rows[!, HEIGHT];
    color = (BRAND, 0.55), markersize = 8, strokewidth = 0,
)

hist!(top_ax, rows[!, DIAMETER]; bins = 30, color = (BRAND, 0.35), strokewidth = 0)
hist!(right_ax, rows[!, HEIGHT]; bins = 30, direction = :x, color = (BRAND, 0.35), strokewidth = 0)

hidedecorations!(top_ax)
hidedecorations!(right_ax)
hidespines!(top_ax)
hidespines!(right_ax)

# --- Save -----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
