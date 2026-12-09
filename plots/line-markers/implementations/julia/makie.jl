# anyplot.ai
# line-markers: Line Plot with Markers
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (Imprint palette) -----------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const MARKERS = [:circle, :utriangle, :rect, :diamond, :dtriangle, :star4, :pentagon, :hexagon]

# Columns: set these to your table's column names
const HOUR = "Inspection Hour"  # role: x
const YIELD_PCT = "Yield (%)"   # role: y
const LINE = "Production line"  # role: series

# Data: replace this block with your own table, for example df = CSV.read("yield.csv", DataFrame)
# Quality-control readings: two production lines sampled at hourly checkpoints.
Random.seed!(42)
hours = 0:11
line_a = 98.2 .+ cumsum(randn(length(hours)) .* 0.6)
line_b = 96.8 .+ cumsum(randn(length(hours)) .* 0.6)
df = DataFrame(
    HOUR => repeat(collect(hours), 2),
    LINE => repeat(["Line A", "Line B"]; inner = length(hours)),
    YIELD_PCT => vcat(line_a, line_b),
)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-markers · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = HOUR,
    ylabel             = YIELD_PCT,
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
    xticks             = sort(unique(skipmissing(df[!, HOUR]))),
)

lines_names = unique(df[!, LINE])
for (i, name) in enumerate(lines_names)
    rows = df[coalesce.(df[!, LINE] .== name, false), :]
    scatterlines!(ax, rows[!, HOUR], coalesce.(rows[!, YIELD_PCT], NaN);
                  color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], linewidth = 3,
                  marker = MARKERS[mod1(i, length(MARKERS))], markersize = i == 1 ? 16 : 18,
                  strokewidth = 1.5, strokecolor = PAGE_BG, label = name)
end

axislegend(ax, LINE; position = :lt, labelcolor = INK_SOFT, titlecolor = INK_SOFT, framevisible = false)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
