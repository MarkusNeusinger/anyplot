# anyplot.ai
# density-rug: Density Plot with Rug Marks
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
BRAND    = colorant"#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
const REACTION_TIME = "Reaction time (ms)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("reaction.csv", DataFrame)
# Cognitive-test reaction times: many typical trials plus a smaller cluster of
# slow-response lapses, so the density shows a second mode the rug confirms.
Random.seed!(42)
typical_times_ms = exp.(0.18 .* randn(190) .+ log(330))
lapse_times_ms   = exp.(0.10 .* randn(30) .+ log(580))
df = DataFrame(REACTION_TIME => vcat(typical_times_ms, lapse_times_ms))

# Plot: reads only df and the constants above
rows = dropmissing(df, [REACTION_TIME])
values = rows[!, REACTION_TIME]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "density-rug · julia · makie · anyplot.ai",
    titlesize         = 26,
    titlecolor        = INK,
    xlabel            = REACTION_TIME,
    ylabel            = "Density",
    xlabelsize        = 18,
    ylabelsize        = 18,
    xticklabelsize    = 15,
    yticklabelsize    = 15,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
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
)

# Smoothed density with a semi-transparent fill so the rug and grid show through
density!(ax, values; color = (BRAND, 0.3), strokecolor = BRAND, strokewidth = 3)

# Rug: one short, slightly transparent tick per observation at its exact value;
# overlapping ticks read darker
vlines!(ax, values; ymin = 0.0, ymax = 0.05, color = (BRAND, 0.55), linewidth = 2)

ylims!(ax, low = 0)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
