# anyplot.ai
# histogram-stepwise: Step Histogram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

Random.seed!(42)

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — 8 hues, theme-independent, hybrid-v3 sort
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green, ALWAYS first series
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3", colorant"#BD8233", colorant"#AE3030",
    colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MODE = "Travel mode"                 # role: group
const COMMUTE = ["Commute time (minutes)"]   # role: values

# Data
# One-way commute times for two travel modes in long format. Overlaid step
# outlines let the shapes be compared without one distribution occluding the other.
Random.seed!(42)
n = 900
cyclist_commutes = max.(28.0 .+ 6.0 .* randn(n), 3.0)
# Roughly a quarter of driver trips hit heavy traffic and run longer,
# giving the distribution a secondary mode beyond a plain bell curve.
driver_base     = 36.0 .+ 7.0 .* randn(n)
congestion_hit  = rand(n) .< 0.28
driver_commutes = max.(driver_base .+ congestion_hit .* (16.0 .+ 8.0 .* rand(n)), 3.0)
df = DataFrame(
    MODE => repeat(["Cyclists", "Drivers"]; inner = n),
    COMMUTE[1] => vcat(cyclist_commutes, driver_commutes),
)

# Plot
title_str = "histogram-stepwise · julia · makie · anyplot.ai"

rows = dropmissing(df, [MODE, COMMUTE[1]])
modes = unique(rows[!, MODE])
values = rows[!, COMMUTE[1]]
# Shared bin edges across modes so the step heights compare as counts
edges = range(minimum(values), maximum(values); length = 31)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 23,
    titlecolor         = INK,
    xlabel             = COMMUTE[1],
    ylabel             = "Number of commuters",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

for (i, mode) in enumerate(modes)
    v = rows[rows[!, MODE] .== mode, COMMUTE[1]]
    stephist!(ax, v; bins = edges, color = IMPRINT_PALETTE[i],
              linewidth = 3.0 + (i - 1), label = mode)
    # Dashed median marker gives each distribution a focal point
    vlines!(ax, [median(v)]; color = (IMPRINT_PALETTE[i], 0.7), linewidth = 2,
            linestyle = :dash, label = "$mode median")
end

# Counts start at zero so the staircase baseline sits on the bottom spine
ylims!(ax, 0, nothing)

axislegend(ax; position = :rt, framevisible = false, labelcolor = INK_SOFT)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
