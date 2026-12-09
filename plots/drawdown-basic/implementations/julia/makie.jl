# anyplot.ai
# drawdown-basic: Drawdown Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Drawdown = loss → semantic red (Imprint palette)
const DRAW_RED = colorant"#AE3030"
# Recovery = new high → Imprint position 1 (anyplot green)
const RECOVER_GREEN = colorant"#009E73"

# Columns: set these to your table's column names
const DAY = "Trading Day"          # role: date
const NAV = "Portfolio value"      # role: price

# Data: replace this block with your own table, for example df = CSV.read("nav.csv", DataFrame)
# 756 trading days: growth → correction (about -30%) → full recovery → new highs → major correction
# (about -53%, still open at the end)
Random.seed!(42)
phase_returns = vcat(
    0.0012 .+ 0.010 .* randn(120),   # bull phase: establish initial high
    -0.0030 .+ 0.016 .* randn(90),   # first correction
    0.0025 .+ 0.012 .* randn(160),   # strong recovery past the previous high
    0.0008 .+ 0.009 .* randn(60),    # consolidation at the new high
    -0.0035 .+ 0.015 .* randn(140),  # major correction
    0.0010 .+ 0.011 .* randn(186),   # partial recovery (unresolved)
)
df = DataFrame(DAY => collect(1:length(phase_returns)), NAV => 100.0 .* cumprod(1.0 .+ phase_returns))

# Plot: reads only df and the constants above
days = df[!, DAY]
n_days = length(days)

# Drawdown: percentage decline from the running maximum
nav = Float64.(coalesce.(df[!, NAV], NaN))  # a missing value becomes a gap
running_peak = accumulate((a, b) -> isnan(b) ? a : max(a, b), nav)
drawdown = (nav .- running_peak) ./ running_peak .* 100.0

max_dd_idx = argmin(replace(drawdown, NaN => Inf))
max_dd_val = drawdown[max_dd_idx]

# Recovery points: days where drawdown returns to near zero after a ≥5% episode
# (let block avoids Julia soft-scope issues in top-level scripts)
recovery_days = let in_ep = false, rdays = Int[]
    for i in 1:n_days
        if drawdown[i] < -5.0
            in_ep = true
        elseif in_ep && drawdown[i] >= -0.5
            push!(rdays, i)
            in_ep = false
        end
    end
    rdays
end

# Max drawdown duration: walk back from the trough to the start of its episode
max_dd_start = let s = max_dd_idx
    while s > 1 && drawdown[s - 1] < -0.5
        s -= 1
    end
    s
end
max_dd_duration = max_dd_idx - max_dd_start + 1

# Recovery time from the trough ("pending" while unresolved)
max_dd_end_idx = findfirst(i -> i > max_dd_idx && drawdown[i] >= -0.5, 1:n_days)
recovery_label = max_dd_end_idx !== nothing ? "$(max_dd_end_idx - max_dd_idx) days" : "pending"

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

# One tick per trading year (252 days) from the first day
year_ticks = vcat(days[1], collect((days[1] + 251):252:days[end]))
year_labels = vcat("Start", ["Year $(k)" for k in 1:(length(year_ticks) - 1)])

ax = Axis(
    fig[1, 1];
    title = "drawdown-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = DAY,
    ylabel = "Drawdown (%)",
    xlabelsize = 14,
    ylabelsize = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xticks = (year_ticks, year_labels),
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.10),
    yminorgridvisible = false,
    xminorgridvisible = false,
)

# Filled drawdown area: more opaque on the dark theme for equal presence
fill_alpha = THEME == "light" ? 0.28 : 0.48
band!(ax, days, drawdown, zeros(n_days); color = (DRAW_RED, fill_alpha))

# Drawdown line
lines!(ax, days, drawdown; color = DRAW_RED, linewidth = 2.2)

# Zero baseline reference
hlines!(ax, [0.0]; color = INK_SOFT, linewidth = 1.0)

# Recovery markers: green triangles on the baseline where the curve returns to a new high
scatter!(ax, Float64.(recovery_days), zeros(length(recovery_days));
    marker = :utriangle,
    color = RECOVER_GREEN,
    markersize = 14,
    strokewidth = 0,
    label = "Recovery to new high",
)

# Max drawdown marker: hollow circle at the trough
scatter!(ax, [Float64(max_dd_idx)], [max_dd_val];
    color = PAGE_BG, markersize = 16,
    strokewidth = 2.5, strokecolor = DRAW_RED)

# Annotation: max drawdown percentage, duration and recovery time, connected to the trough
ann_x = min(Float64(max_dd_idx) + 30, Float64(n_days) - 160)
ann_y = max_dd_val * 0.55
stats_text = "Max DD: $(round(max_dd_val, digits=1))%\nDuration: $(max_dd_duration) days\nRecovery: $(recovery_label)"
annotation!(ax, ann_x, ann_y, Float64(max_dd_idx), max_dd_val;
    text = stats_text,
    align = (:left, :center),
    labelspace = :data,
    color = INK_SOFT,
    textcolor = INK,
    fontsize = 13,
    style = Ann.Styles.Line(),
    path = Ann.Paths.Line(),
    linewidth = 1.5,
)

# Key for the recovery markers
axislegend(ax; position = :rb, framevisible = false, labelcolor = INK, labelsize = 13)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
