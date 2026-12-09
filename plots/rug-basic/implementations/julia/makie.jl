# anyplot.ai
# rug-basic: Basic Rug Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 84/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]  # Imprint palette position 1 — ALWAYS first series

# Columns: set this to your table's column name
const COMMUTE = "Commute Duration (minutes)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("commutes.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    COMMUTE => vcat(18.0 .+ 3.0 .* randn(110), 32.0 .+ 4.0 .* randn(70)),
)

# Plot — stacked panels sharing an x-axis: histogram on top, rug strip below
commute_minutes = Float64.(dropmissing(df, COMMUTE)[!, COMMUTE])
title_str = "Daily Commute Duration · rug-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax_hist = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 20,
    titlecolor        = INK,
    ylabel            = "Number of Days",
    ylabelsize        = 14,
    ylabelcolor       = INK,
    yticklabelsize    = 12,
    yticklabelcolor   = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    bottomspinevisible = false,
    leftspinecolor    = INK_SOFT,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible      = false,
)

ax_rug = Axis(
    fig[2, 1];
    xlabel            = COMMUTE,
    xlabelsize        = 14,
    xlabelcolor       = INK,
    xticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinecolor  = INK_SOFT,
)
hideydecorations!(ax_rug)
hidexdecorations!(ax_hist; grid = false)

bin_edges = range(minimum(commute_minutes), maximum(commute_minutes); length = 17)
hist!(ax_hist, commute_minutes;
      bins = bin_edges, color = (BRAND, 0.6), strokecolor = PAGE_BG, strokewidth = 1.2)

# Rug ticks — one short vertical segment per observation, thin and light so
# density variation stays legible even where observations overlap heavily
rug_segments = Vector{Point2f}(undef, 2 * length(commute_minutes))
for (i, v) in enumerate(commute_minutes)
    rug_segments[2i - 1] = Point2f(v, 0.15)
    rug_segments[2i]     = Point2f(v, 0.85)
end
linesegments!(ax_rug, rug_segments; color = (BRAND, 0.45), linewidth = 1.5)

linkxaxes!(ax_hist, ax_rug)
ylims!(ax_rug, 0, 1)
rowsize!(fig.layout, 2, Relative(0.14))
rowgap!(fig.layout, 1, 6)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
