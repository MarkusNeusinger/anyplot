# anyplot.ai
# indicator-bollinger: Bollinger Bands Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using Random
using Statistics
using Dates
using DataFrames

# --- Theme tokens -------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — first series ALWAYS brand green
IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (price line)
    colorant"#C475FD",  # 2 — lavender (band envelope + band-width panel)
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
WINDOW = 20      # standard Bollinger period (days)
NUM_STD = 2      # standard deviation multiple for the bands

# Columns: set these to your table's column names
const DATE = "Date"                # role: date
const CLOSE = "Close price (USD)"  # role: close
const SMA = "20-day SMA"           # role: sma
const UPPER = "Upper band"         # role: upper_band
const LOWER = "Lower band"         # role: lower_band

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
# Daily closes for 120 trading days with an engineered volatility squeeze
# followed by a breakout. The bands stay NaN until a full window is available.
Random.seed!(42)
n_days = 120
trading_dates = Date[]
current_date = Date(2024, 1, 2)
while length(trading_dates) < n_days
    if Dates.dayofweek(current_date) <= 5
        push!(trading_dates, current_date)
    end
    global current_date += Day(1)
end
calm_returns = randn(45) .* 2.2
squeeze_returns = randn(35) .* 0.6
breakout_returns = randn(n_days - 80) .* 2.8 .+ 0.9
close_price = 150.0 .+ cumsum(vcat(calm_returns, squeeze_returns, breakout_returns))
sma_values = [i < WINDOW ? NaN : mean(close_price[(i - WINDOW + 1):i]) for i in 1:n_days]
std_values = [i < WINDOW ? NaN : std(close_price[(i - WINDOW + 1):i]) for i in 1:n_days]
df = DataFrame(
    DATE => trading_dates,
    CLOSE => close_price,
    SMA => sma_values,
    UPPER => sma_values .+ NUM_STD .* std_values,
    LOWER => sma_values .- NUM_STD .* std_values,
)

# Plot: reads only df and the constants above
trading_day = 1:nrow(df)
band_range = findall(x -> !ismissing(x) && !isnan(x), df[!, SMA])
band_width = coalesce.(df[band_range, UPPER] .- df[band_range, LOWER], NaN)
close_values = coalesce.(df[!, CLOSE], NaN)
upper_values = coalesce.(df[band_range, UPPER], NaN)
lower_values = coalesce.(df[band_range, LOWER], NaN)
sma_values_plot = coalesce.(df[band_range, SMA], NaN)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax_price = Axis(
    fig[1, 1];
    title              = "indicator-bollinger · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    ylabel             = "Price (USD)",
    ylabelsize         = 14,
    ylabelcolor        = INK,
    yticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xticksvisible      = false,
    xticklabelsvisible = false,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible  = false,
)

# Linked sub-panel: band width (upper - lower) makes the volatility
# squeeze/breakout pattern explicit instead of leaving it implicit in the
# envelope's visual width alone.
ax_width = Axis(
    fig[2, 1];
    xlabel            = DATE,
    ylabel            = "Band width (USD)",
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
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
)

linkxaxes!(ax_price, ax_width)

tick_positions = 1:15:nrow(df)
ax_width.xticks = (tick_positions, Dates.format.(df[tick_positions, DATE], "u d"))

band_plot = band!(
    ax_price, band_range, lower_values, upper_values;
    color = (IMPRINT_PALETTE[2], 0.18),
)
lines!(ax_price, band_range, upper_values; color = IMPRINT_PALETTE[2], linewidth = 1.5)
lines!(ax_price, band_range, lower_values; color = IMPRINT_PALETTE[2], linewidth = 1.5)
sma_line = lines!(ax_price, band_range, sma_values_plot; color = INK, linestyle = :dash, linewidth = 2)
close_line = lines!(
    ax_price, trading_day, close_values;
    color = IMPRINT_PALETTE[1], linewidth = 3,
)

lines!(ax_width, band_range, band_width; color = IMPRINT_PALETTE[2], linewidth = 2)

Legend(
    fig[1:2, 2],
    [close_line, sma_line, band_plot],
    ["Close price", "$(WINDOW)-day SMA", "Bands (±$(NUM_STD)σ)"];
    framevisible   = false,
    labelcolor     = INK,
    backgroundcolor = :transparent,
)
rowsize!(fig.layout, 1, Relative(0.68))
rowsize!(fig.layout, 2, Relative(0.32))
colsize!(fig.layout, 1, Relative(0.86))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
