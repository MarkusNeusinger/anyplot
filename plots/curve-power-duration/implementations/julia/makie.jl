# anyplot.ai
# curve-power-duration: Mean-Maximal Power Duration Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-13

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (Imprint palette — always first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const REF_DURATIONS = [5.0, 60.0, 300.0, 1_200.0]  # s — sprint, 1 min, 5 min, FTP proxy
const REF_LABELS    = ["5 s", "1 min", "5 min", "20 min (FTP)"]
const TICK_VALUES   = [1.0, 5.0, 30.0, 60.0, 300.0, 1_200.0, 3_600.0, 18_000.0]
const TICK_LABELS   = ["1 s", "5 s", "30 s", "1 min", "5 min", "20 min", "1 h", "5 h"]

# Columns: set these to your table's column names
const DURATION    = "Duration"                 # role: duration_s
const POWER       = "Power (W)"                # role: power_w
const MODEL_POWER = "Critical power model (W)" # role: model_power_w

# Data: replace this block with your own table, for example df = CSV.read("mmp.csv", DataFrame)
Random.seed!(42)
cp      = 280.0     # W — aerobic asymptote (critical power) of a well-trained cyclist
w_prime = 20_000.0  # J — anaerobic work capacity (W′)
p_max   = 1_100.0   # W — neuromuscular peak at 1 s
n_emp   = 45
dur     = exp.(range(log(1.0), log(18_000.0); length = n_emp))
model   = [cp + w_prime / t for t in dur]
# At short durations the neuromuscular cap limits power below the CP model
base    = [min(p_max * t^(-0.05), m) for (t, m) in zip(dur, model)]
weights = [exp(-((log(t) - log(300.0))^2) / (2.0 * log(8.0)^2)) for t in dur]
df = DataFrame(
    DURATION    => dur,
    POWER       => base .+ abs.(randn(n_emp)) .* 12.0 .* weights,
    MODEL_POWER => model,
)

# Plot: reads only df and the constants above
dur_emp   = coalesce.(df[!, DURATION], NaN)
power_emp = coalesce.(df[!, POWER], NaN)

# Recover CP and W′ from the model column: P = CP + W′ · (1/t) is linear in 1/t
rows    = dropmissing(df, [DURATION, MODEL_POWER])
inv_t   = 1 ./ rows[!, DURATION]
w_fit   = sum((inv_t .- mean(inv_t)) .* (rows[!, MODEL_POWER] .- mean(rows[!, MODEL_POWER]))) /
          sum((inv_t .- mean(inv_t)) .^ 2)
cp_fit  = mean(rows[!, MODEL_POWER]) - w_fit * mean(inv_t)

# Dense model curve, clipped where it leaves the display range
x_min, x_max = extrema(skipmissing(df[!, DURATION]))
y_min = floor(0.7 * cp_fit; digits = -1)
y_max = ceil(1.14 * maximum(skipmissing(df[!, POWER])); digits = -1)
dur_model = exp.(range(log(x_min), log(x_max); length = 300))
model_all = cp_fit .+ w_fit ./ dur_model
model_mask = model_all .<= y_max
mt = dur_model[model_mask]
mp = model_all[model_mask]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "curve-power-duration · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DURATION,
    ylabel            = POWER,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xscale            = log10,
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = (INK, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

xlims!(ax, x_min, x_max)
ylims!(ax, y_min, y_max)

# Reference duration vertical lines (drawn first so data layers render on top)
for d in REF_DURATIONS
    vlines!(ax, [d]; color = (INK_SOFT, 0.45), linewidth = 1.0, linestyle = :dash)
end

# W′ reserve zone — band! fill between CP asymptote and model line (Makie-native primitive)
band!(ax, mt, fill(cp_fit, length(mt)), mp;
    color = (IMPRINT_PALETTE[3], 0.14),
)

# Area fill under MMP curve — band! adds depth and makes the primary data the focal point
band!(ax, dur_emp, fill(y_min, length(dur_emp)), power_emp;
    color = (IMPRINT_PALETTE[1], 0.08),
)

# CP model overlay (dashed, Imprint position 3 — blue)
lines!(ax, mt, mp;
    color     = IMPRINT_PALETTE[3],
    linewidth = 2.5,
    linestyle = :dash,
    label     = "CP model:  P = CP + W′/t",
)

# Empirical MMP curve (solid, Imprint position 1 — brand green)
lines!(ax, dur_emp, power_emp;
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.0,
    label     = "Mean-maximal power (empirical)",
)
scatter!(ax, dur_emp, power_emp;
    color       = IMPRINT_PALETTE[1],
    markersize  = 8,
    strokewidth = 1,
    strokecolor = PAGE_BG,
)

# CP asymptote horizontal line (dotted, muted)
hlines!(ax, [cp_fit]; color = (INK_MUTED, 0.85), linewidth = 1.5, linestyle = :dot)

# CP asymptote label
text!(ax, 0.5 * sqrt(x_min * x_max), cp_fit + 0.015 * (y_max - y_min);
    text     = "CP = $(round(Int, cp_fit)) W",
    color    = INK_MUTED,
    fontsize = 14,
    align    = (:left, :bottom),
)

# Reference duration labels at the top of each vertical marker
for (d, lbl) in zip(REF_DURATIONS, REF_LABELS)
    text!(ax, d, y_max - 0.025 * (y_max - y_min);
        text     = lbl,
        color    = INK_SOFT,
        fontsize = 14,
        align    = (:center, :top),
    )
end

# Human-readable x-axis tick labels (log scale, data-space positions)
ax.xticks = (TICK_VALUES, TICK_LABELS)

axislegend(ax;
    position        = :rt,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.4),
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    padding         = (10, 10, 8, 8),
    labelsize       = 12,
    patchsize       = (24, 8),
    rowgap          = 4,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
