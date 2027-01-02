# anyplot.ai
# curve-power-duration: Mean-Maximal Power Duration Curve
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-02

using CairoMakie
using Colors
using DataFrames
using Random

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
const REF_DUR    = [5.0, 60.0, 300.0, 1_200.0]  # s — reference durations named by the spec
const REF_LABELS = ["5 s", "1 min", "5 min", "20 min (FTP)"]
const TICK_DUR   = [1.0, 5.0, 30.0, 60.0, 300.0, 1_200.0, 3_600.0, 18_000.0]
const TICK_LABELS = ["1 s", "5 s", "30 s", "1 min", "5 min", "20 min", "1 h", "5 h"]

# Monotone cubic (PCHIP) interpolation: smooth through the anchors, never overshooting between them
function pchip(x, y, xq)
    h = diff(x)
    d = diff(y) ./ h
    n = length(x)
    m = [d[1]; [d[i - 1] * d[i] <= 0 ? 0.0 : 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in 2:n - 1]; d[end]]
    return map(xq) do q
        i = min(max(searchsortedlast(x, q), 1), n - 1)
        s = (q - x[i]) / h[i]
        (2s^3 - 3s^2 + 1) * y[i] + (s^3 - 2s^2 + s) * h[i] * m[i] + (-2s^3 + 3s^2) * y[i + 1] + (s^3 - s^2) * h[i] * m[i + 1]
    end
end

# Columns: set these to your table's column names
const DURATION = "Duration"                     # role: duration_s
const POWER    = "Power (W)"                    # role: power_w
const MODEL    = "CP model: P = CP + W′/t"      # role: model_power_w
const CP_COL   = "Critical power (W)"           # role: extra

# Data: replace this block with your own table, for example df = CSV.read("power.csv", DataFrame)
Random.seed!(42)
cp      = 280.0     # W — aerobic asymptote (critical power)
w_prime = 20_000.0  # J — anaerobic work capacity (W′)
p_max   = 1_100.0   # W — neuromuscular peak at 1 s
n_emp   = 45
dur     = exp.(range(log(1.0), log(18_000.0); length = n_emp))
# Mean-maximal power anchors (duration in s, power in W); the curve is smoothed log-log through them (PCHIP)
anchor_t = [1.0, 5.0, 30.0, 60.0, 120.0, 300.0, 1_200.0, 18_000.0]
anchor_p = [p_max, 925.0, 690.0, 560.0, 440.0, 342.0, 296.0, 270.0]
base     = exp.(pchip(log.(anchor_t), log.(anchor_p), log.(dur)))
# A longer effort contains every shorter one, so the best power can only fall: small dips, then a running minimum
power   = accumulate(min, base .- abs.(randn(n_emp)) .* 3.0 .* (dur .> 1.0))
df = DataFrame(
    DURATION => dur,
    POWER    => power,
    MODEL    => [cp + w_prime / t for t in dur],
    CP_COL   => fill(cp, n_emp),
)

# Plot: reads only df and the constants above
cp_fit  = first(df[!, CP_COL])
y_lo    = minimum(skipmissing(df[!, POWER])) * 0.7
y_hi    = maximum(skipmissing(df[!, POWER])) * 1.14
x_lo, x_hi = extrema(skipmissing(df[!, DURATION]))

# Display range: hide the model where it diverges off the chart at very short durations
model_shown = [p <= y_hi ? p : NaN for p in coalesce.(df[!, MODEL], NaN)]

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
    xticks            = (TICK_DUR, TICK_LABELS),
)

xlims!(ax, x_lo, x_hi)
ylims!(ax, y_lo, y_hi)

# Reference duration markers stop below their labels (drawn first so data layers render on top)
for dur_ref in REF_DUR
    vlines!(ax, [dur_ref]; ymax = 0.89, color = (INK_SOFT, 0.45), linewidth = 1.0, linestyle = :dash)
end

# Empirical MMP curve (solid, Imprint position 1 — brand green)
lines!(ax, coalesce.(df[!, DURATION], NaN), coalesce.(df[!, POWER], NaN);
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.0,
    label     = "Mean-maximal power (empirical)",
)
scatter!(ax, coalesce.(df[!, DURATION], NaN), coalesce.(df[!, POWER], NaN);
    color       = IMPRINT_PALETTE[1],
    markersize  = 8,
    strokewidth = 1,
    strokecolor = PAGE_BG,
)

# CP model overlay (dashed, Imprint position 3 — blue), drawn after the empirical curve so its dashes stay visible where the two coincide
lines!(ax, coalesce.(df[!, DURATION], NaN), model_shown;
    color     = IMPRINT_PALETTE[3],
    linewidth = 2.5,
    linestyle = :dash,
    label     = MODEL,
)

# CP asymptote line and label
hlines!(ax, [cp_fit]; color = (INK_MUTED, 0.85), linewidth = 1.5, linestyle = :dot)
text!(ax, 150.0 * x_lo, cp_fit + 0.012 * (y_hi - y_lo);
    text     = "CP = $(round(Int, cp_fit)) W",
    color    = INK_MUTED,
    fontsize = 14,
    align    = (:left, :bottom),
)

# Reference duration labels sit above the top of each marker
for (dur_ref, lbl) in zip(REF_DUR, REF_LABELS)
    text!(ax, dur_ref, y_lo + 0.905 * (y_hi - y_lo);
        text     = lbl,
        color    = INK_SOFT,
        fontsize = 14,
        align    = (:center, :bottom),
    )
end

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
