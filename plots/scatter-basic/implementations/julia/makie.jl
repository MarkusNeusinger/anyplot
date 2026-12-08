# anyplot.ai
# scatter-basic: Basic Scatter Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-25

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const HEIGHT = "Height (cm)"  # role: x
const WEIGHT = "Weight (kg)"  # role: y

# Data: adult height vs weight, simulated health study. Replace with your own table, for example df = CSV.read("study.csv", DataFrame)
Random.seed!(42)
n = 150
height_cm = 170.0 .+ 10.0 .* randn(n)
weight_kg = 0.5 .* height_cm .+ 5.0 .* randn(n) .- 15.0
df = DataFrame(HEIGHT => height_cm, WEIGHT => weight_kg)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "scatter-basic · julia · makie · anyplot.ai",
    titlesize         = 23,
    titlecolor        = INK,
    xlabel            = HEIGHT,
    ylabel            = WEIGHT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticksvisible     = false,
    yticksvisible     = false,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

scatter!(
    ax, coalesce.(df[!, HEIGHT], NaN), coalesce.(df[!, WEIGHT], NaN);
    color       = (IMPRINT_PALETTE[1], 0.7),
    markersize  = 12,
    strokewidth = 1,
    strokecolor = PAGE_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
