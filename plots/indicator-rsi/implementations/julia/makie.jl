# anyplot.ai
# indicator-rsi: RSI Technical Indicator Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Dates
using Random
using Statistics

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette — first series always brand green
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const RSI_COLOR        = IMPRINT_PALETTE[1]  # brand green
const OVERBOUGHT_COLOR = IMPRINT_PALETTE[5]  # matte red — semantic: reversal risk
const OVERSOLD_COLOR   = IMPRINT_PALETTE[3]  # blue — semantic: cool / opportunity

# Constants: the RSI scale and its conventional levels
const PERIOD      = 14
const SCALE_MIN   = 0
const SCALE_MAX   = 100
const OVERBOUGHT  = 70
const OVERSOLD    = 30
const CENTERLINE  = 50

# Columns: set these to your table's column names
const DATE = "Trading Date"                   # role: date
const RSI  = "RSI (14-period)"                # role: rsi

# Data: replace this block with your own table, for example df = CSV.read("rsi.csv", DataFrame)
Random.seed!(42)
n_days = 141
start_date = Date(2024, 3, 1)
all_days = collect(start_date:Day(1):(start_date + Day(260)))
trading_days = filter(d -> dayofweek(d) <= 5, all_days)[1:n_days]

# Three drift regimes (rally, selloff, choppy recovery) so RSI visibly
# crosses both the overbought and oversold thresholds, not just the middle band.
prices = Vector{Float64}(undef, n_days)
prices[1] = 148.0
for i in 2:n_days
    drift = i <= 40 ? 0.55 : (i <= 75 ? -0.60 : 0.05)
    sigma = i <= 40 ? 0.9 : (i <= 75 ? 1.0 : 1.4)
    prices[i] = prices[i - 1] + randn() * sigma + drift
end

changes = diff(prices)
gains = max.(changes, 0.0)
losses = max.(-changes, 0.0)

# Wilder's smoothing for the RSI
avg_gain = zeros(length(gains))
avg_loss = zeros(length(gains))
avg_gain[PERIOD] = mean(gains[1:PERIOD])
avg_loss[PERIOD] = mean(losses[1:PERIOD])
for i in (PERIOD + 1):length(gains)
    avg_gain[i] = (avg_gain[i - 1] * (PERIOD - 1) + gains[i]) / PERIOD
    avg_loss[i] = (avg_loss[i - 1] * (PERIOD - 1) + losses[i]) / PERIOD
end
rsi_full = 100.0 .- 100.0 ./ (1.0 .+ avg_gain ./ avg_loss)

df = DataFrame(
    DATE => trading_days[(PERIOD + 2):end],
    RSI => rsi_full[(PERIOD + 1):end],
)

# Plot: reads only df and the constants above
dates = df[!, DATE]
rsi_values = coalesce.(df[!, RSI], NaN)
x = 1:nrow(df)
tick_idx = 1:20:nrow(df)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "indicator-rsi · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DATE,
    ylabel            = RSI,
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
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible      = false,
    xticks            = (collect(x[tick_idx]), Dates.format.(dates[tick_idx], "u d")),
    xticklabelrotation = pi / 6,
    yticks            = ([SCALE_MIN, OVERSOLD, CENTERLINE, OVERBOUGHT, SCALE_MAX],
                         string.([SCALE_MIN, OVERSOLD, CENTERLINE, OVERBOUGHT, SCALE_MAX])),
)

ylims!(ax, SCALE_MIN, SCALE_MAX)

# Overbought / oversold reference zones
hspan!(ax, OVERBOUGHT, SCALE_MAX; color = RGBAf(OVERBOUGHT_COLOR.r, OVERBOUGHT_COLOR.g, OVERBOUGHT_COLOR.b, 0.12))
hspan!(ax, SCALE_MIN, OVERSOLD; color = RGBAf(OVERSOLD_COLOR.r, OVERSOLD_COLOR.g, OVERSOLD_COLOR.b, 0.12))

# Threshold and centerline references
hlines!(ax, [OVERBOUGHT, OVERSOLD]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
hlines!(ax, [CENTERLINE]; color = INK_MUTED, linestyle = :dot, linewidth = 1.2)

# Alpha-blended fill from the centerline to the RSI line, reinforcing
# distance-from-neutral at a glance (band! fills between two curves).
band!(
    ax, x, min.(rsi_values, CENTERLINE), max.(rsi_values, CENTERLINE);
    color = RGBAf(RSI_COLOR.r, RSI_COLOR.g, RSI_COLOR.b, 0.15),
)

lines!(ax, x, rsi_values; color = RSI_COLOR, linewidth = 3)

# Data-aware label placement: anchor each zone label at the point of
# greatest vertical clearance from the RSI line within the opening window,
# rather than a fixed x[1] that could collide with the line for other seeds.
early_window = 1:max(1, round(Int, length(x) * 0.2))
ob_idx = early_window[argmin(rsi_values[early_window])]
os_idx = early_window[argmax(rsi_values[early_window])]

text!(ax, x[ob_idx], SCALE_MAX - 4; text = "Overbought", color = INK_SOFT, fontsize = 12, align = (:left, :top))
text!(ax, x[os_idx], SCALE_MIN + 4; text = "Oversold", color = INK_SOFT, fontsize = 12, align = (:left, :bottom))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
