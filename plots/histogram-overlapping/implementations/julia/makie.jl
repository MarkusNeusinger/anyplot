# anyplot.ai
# histogram-overlapping: Overlapping Histograms
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const BINS = 30           # histogram intervals shared by every group
const FILL_ALPHA = 0.42   # semi-transparent fills keep the group behind visible

# Columns: set these to your table's column names
const RESPONSE_TIME = "Response Time (ms)"  # role: values
const CONDITION = "Condition"               # role: group

# Data: replace this block with your own table, for example df = CSV.read("trials.csv", DataFrame)
Random.seed!(42)
n_per_group = 220
df = DataFrame(
    RESPONSE_TIME => vcat(
        240 .+ 35 .* randn(n_per_group),
        265 .+ 42 .* randn(n_per_group),
        225 .+ 30 .* randn(n_per_group),
    ),
    CONDITION => repeat(["Baseline", "Added Latency", "Optimized"]; inner = n_per_group),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [RESPONSE_TIME, CONDITION])
groups = unique(rows[!, CONDITION])
lo, hi = extrema(rows[!, RESPONSE_TIME])
pad = (hi - lo) / 50
bin_edges = range(lo - pad, hi + pad; length = BINS + 1)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "histogram-overlapping · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = RESPONSE_TIME,
    ylabel             = "Number of Trials",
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
)

for (i, g) in enumerate(groups)
    vals = rows[rows[!, CONDITION] .== g, RESPONSE_TIME]
    hist!(ax, vals; bins = bin_edges, color = (IMPRINT_PALETTE[i], FILL_ALPHA),
          strokewidth = 2, strokecolor = IMPRINT_PALETTE[i], label = string(g))
end

# A linked secondary y-axis overlays smoothed density outlines so each group's
# shape stays traceable through the dense overlap.
ax2 = Axis(
    fig[1, 1];
    yaxisposition      = :right,
    backgroundcolor    = :transparent,
    ylabel             = "Density",
    ylabelsize         = 14,
    ylabelcolor        = INK_SOFT,
    yticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    leftspinevisible   = false,
    rightspinecolor    = INK_SOFT,
    topspinevisible    = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)
hidexdecorations!(ax2)
linkxaxes!(ax, ax2)
xlims!(ax, first(bin_edges) - pad, last(bin_edges) + pad)

for (i, g) in enumerate(groups)
    vals = rows[rows[!, CONDITION] .== g, RESPONSE_TIME]
    density!(ax2, vals; color = :transparent, strokecolor = IMPRINT_PALETTE[i], strokewidth = 2)
end

# Bars rise from zero: both y axes start at 0 so the baseline sits on the spine.
ylims!(ax; low = 0)
ylims!(ax2; low = 0)

axislegend(ax, CONDITION; position = :rt, labelsize = 12, titlesize = 12, labelcolor = INK_SOFT,
           titlecolor = INK, framevisible = false, backgroundcolor = :transparent)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
