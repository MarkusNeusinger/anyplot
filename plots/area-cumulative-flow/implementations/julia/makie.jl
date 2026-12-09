# anyplot.ai
# area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-19

using CairoMakie
using Colors
using Random
using Dates
using DataFrames
using Statistics

Random.seed!(42)

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEV_BG  = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — position 1 (#009E73) is always the first series
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const DATE  = "Date"            # role: date
const STAGE = "Stage"           # role: stage
const COUNT = "Cumulative Items" # role: count

# Data: replace this block with your own table, for example df = CSV.read("flow.csv", DataFrame).
# 90-day Kanban board, Backlog -> Analysis -> Development -> Testing -> Done.
# Each stage's cumulative curve is the arrival curve re-sampled at a dwell
# offset, so the gap between adjacent curves is the WIP of the stage between.
# Development has a time-varying dwell that bulges mid-range (a hiring
# crunch) and drains by the end.
Random.seed!(42)
n_days = 90
t = collect(1:n_days)
backlog_cum = cumsum(rand(2:6, n_days))
analysis_cum = backlog_cum[clamp.(t .- 4, 1, n_days)]
crunch = clamp.(1 .- abs.(t .- 50) ./ 25, 0.0, 1.0)
development_cum = analysis_cum[clamp.(t .- round.(Int, 5 .+ 16 .* crunch), 1, n_days)]
testing_cum = development_cum[clamp.(t .- 4, 1, n_days)]
done_cum = testing_cum[clamp.(t .- 3, 1, n_days)]
df = DataFrame(
    DATE => repeat(Date(2024, 3, 3) .+ Day.(0:(n_days - 1)), 5),
    STAGE => repeat(["Backlog", "Analysis", "Development", "Testing", "Done"]; inner = n_days),
    COUNT => vcat(backlog_cum, analysis_cum, development_cum, testing_cum, done_cum),
)

# Plot: reads only df and the constants above
stages = unique(df[!, STAGE])
n_stage = length(stages)
dates = df[df[!, STAGE] .== stages[1], DATE]
day_index = 1:length(dates)

# A 5-day centered moving average softens day-to-day arrival noise. It is
# linear, so it keeps each curve non-decreasing and the curves ordered.
smooth_curve(x, half) = [mean(x[max(1, i - half):min(length(x), i + half)]) for i in eachindex(x)]

curves = [smooth_curve(coalesce.(df[df[!, STAGE] .== s, COUNT], NaN), 2) for s in stages]
stage_lowers = [curves[2:end]; [zeros(length(dates))]]
top = maximum(maximum.(curves))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "area-cumulative-flow · julia · makie · anyplot.ai",
    titlesize          = 24,
    titlecolor         = INK,
    xlabel             = DATE,
    ylabel             = COUNT,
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

# Shade and label the window where the widest band (the queue waiting for the
# next stage) is above 60% of its peak; drawn first so the bands sit on top.
thickness = curves .- stage_lowers
wide = argmax(maximum.(thickness[1:max(1, n_stage - 1)]))
in_window = findall(>(0.6 * maximum(thickness[wide])), thickness[wide])
vspan!(ax, first(in_window), last(in_window); color = RGBAf(INK.r, INK.g, INK.b, 0.06))
text!(ax, mean(extrema(in_window)), top * 0.97;
      text = "$(stages[min(wide + 1, n_stage)]) bottleneck window", align = (:center, :top),
      color = INK_SOFT, fontsize = 13)

# Bands stacked earliest stage on top, latest at the bottom
for i in 1:n_stage
    band!(ax, day_index, stage_lowers[i], curves[i];
          color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], label = stages[i])
end

# Thin page-background strokes crisp up the boundaries between bands
for curve in curves
    lines!(ax, day_index, curve; color = PAGE_BG, linewidth = 1.5)
end

xlims!(ax, 1, length(dates))
ylims!(ax, 0, top * 1.05)

tick_idx = 1:15:length(dates)
ax.xticks = (Float64.(collect(tick_idx)), Dates.format.(dates[tick_idx], "u dd"))

Legend(
    fig[1, 2], ax, STAGE;
    framevisible    = false,
    backgroundcolor = ELEV_BG,
    labelcolor      = INK_SOFT,
    titlecolor      = INK,
)
colsize!(fig.layout, 1, Relative(0.84))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
