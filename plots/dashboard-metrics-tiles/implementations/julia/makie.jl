# anyplot.ai
# dashboard-metrics-tiles: Real-Time Dashboard Tiles
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette, all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Status colors use the semantic anchors (style guide, "Semantic exception"):
# brand green = good, amber anchor = warning, matte red = critical.
const STATUS_COLORS = Dict(
    "good"     => IMPRINT_PALETTE[1],
    "warning"  => colorant"#DDCC77",
    "critical" => IMPRINT_PALETTE[5],
)

# Columns: set these to your table's column names
const METRIC_NAME = "Metric"                  # role: metric_name
const CURRENT_VALUE = "Current value"         # role: current_value
const STEP = "Period"                         # role: extra
const HISTORY = "Recent history"              # role: history
const CHANGE_PERCENT = "Change (%)"           # role: change_percent
const STATUS = "Status"                       # role: status
const DISPLAY_VALUE = "Displayed value"       # role: extra
const LOWER_IS_BETTER = "Lower is better"     # role: extra

# Data: replace this block with your own table, for example df = CSV.read("metrics.csv", DataFrame)
# Six KPI tiles for an operations dashboard. Each row holds a current value,
# a 20-point recent-trend history, and the change against the prior period.
Random.seed!(42)
metric_names = ["CPU Usage", "Memory Usage", "Response Time", "Error Rate", "Throughput", "Disk I/O"]
changes      = [-5.2, 8.4, -15.3, 12.1, 6.7, 3.1]
current_values = [45.0, 72.0, 120.0, 2.3, 1450.0, 68.0]
n_points     = 20
# Each history starts where the printed change says it did and ends at the
# printed value; the noise is tapered to zero at both ends.
histories    = Vector{Vector{Float64}}()
for i in eachindex(metric_names)
    first_value = current_values[i] / (1.0 + changes[i] / 100)
    trend = range(first_value, current_values[i]; length = n_points)
    taper = sin.(range(0.0, pi; length = n_points))
    noise = randn(n_points) .* (0.02 * current_values[i]) .* taper
    push!(histories, collect(trend) .+ noise)
end
n_tiles = length(metric_names)
display_values = ["45%", "72%", "120 ms", "2.3%", "1,450 req/s", "68%"]
statuses       = ["good", "warning", "good", "critical", "good", "warning"]
lower_better   = [true, true, true, true, false, true]
# One row per metric and period: the history is the HISTORY column of each metric's rows
df = DataFrame(
    METRIC_NAME     => repeat(metric_names; inner = n_points),
    STEP            => repeat(1:n_points, n_tiles),
    HISTORY         => reduce(vcat, histories),
    CURRENT_VALUE   => repeat(current_values; inner = n_points),
    DISPLAY_VALUE   => repeat(display_values; inner = n_points),
    CHANGE_PERCENT  => repeat(changes; inner = n_points),
    STATUS          => repeat(statuses; inner = n_points),
    LOWER_IS_BETTER => repeat(lower_better; inner = n_points),
)

# Plot: reads only df and the constants above
title_text = "dashboard-metrics-tiles · julia · makie · anyplot.ai"
tiles = groupby(df, METRIC_NAME)
n_tiles = length(tiles)
n_cols = n_tiles <= 4 ? 2 : n_tiles <= 9 ? 3 : 4

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = 36,
)

Label(fig[1, 1:n_cols], title_text; fontsize = 30, color = INK, font = :bold, halign = :center)

for (i, rows) in enumerate(tiles)
    tile = first(rows)
    row = 2 + div(i - 1, n_cols)
    col = 1 + mod(i - 1, n_cols)

    accent = get(STATUS_COLORS, tile[STATUS], IMPRINT_PALETTE[3])
    rising = tile[CHANGE_PERCENT] >= 0
    favorable = rising != tile[LOWER_IS_BETTER]
    change_color = favorable ? IMPRINT_PALETTE[1] : IMPRINT_PALETTE[5]
    change_label = (rising ? "+" : "") * string(round(tile[CHANGE_PERCENT]; digits = 1)) * "%"
    arrow_marker = rising ? :utriangle : :dtriangle

    ax = Axis(
        fig[row, col];
        limits = (0, 1, 0, 1),
        backgroundcolor = ELEVATED_BG,
        topspinecolor = accent,
        rightspinecolor = accent,
        leftspinecolor = accent,
        bottomspinecolor = accent,
        spinewidth = 2.5,
    )
    hidedecorations!(ax)

    # Value + metric name
    text!(ax, 0.06, 0.92; text = tile[DISPLAY_VALUE], fontsize = 38, color = INK,
          font = :bold, align = (:left, :top))
    text!(ax, 0.06, 0.60; text = tile[METRIC_NAME], fontsize = 16, color = INK_SOFT,
          align = (:left, :top))

    # Change indicator: triangle marker + signed percentage
    scatter!(ax, [0.80], [0.90]; marker = arrow_marker, markersize = 16,
             color = change_color, strokewidth = 0)
    text!(ax, 0.85, 0.90; text = change_label, fontsize = 17, color = change_color,
          font = :bold, align = (:left, :center))

    # Sparkline fills the band below the label, scaled to its own range
    history = Float64.(coalesce.(sort(rows, STEP)[!, HISTORY], NaN))
    valid = .!isnan.(history)
    if count(valid) >= 2
        lo, hi = extrema(history[valid])
        normed = (history[valid] .- lo) ./ max(hi - lo, eps())
        xs = range(0.06, 0.94; length = length(history))[valid]
        ys = 0.08 .+ 0.37 .* normed
        lines!(ax, xs, ys; color = accent, linewidth = 3)
    end
end

colgap!(fig.layout, 28)
rowgap!(fig.layout, 24)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
