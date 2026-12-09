# anyplot.ai
# density-basic: Basic Density Plot
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-30

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens — Imprint palette
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const COMMUTE = "Commute duration (minutes)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("commutes.csv", DataFrame)
Random.seed!(42)
df = DataFrame(COMMUTE => clamp.(exp.(randn(400) .* 0.35 .+ 3.2), 6.0, 90.0))

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "density-basic · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    xlabel             = COMMUTE,
    ylabel             = "Density",
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

density!(ax, collect(skipmissing(df[!, COMMUTE]));
    color       = (IMPRINT_PALETTE[1], THEME == "dark" ? 0.40 : 0.30),
    strokecolor = IMPRINT_PALETTE[1],
    strokewidth = 3,
)

ylims!(ax, 0, nothing)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
