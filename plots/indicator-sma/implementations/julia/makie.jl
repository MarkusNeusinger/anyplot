# anyplot.ai
# indicator-sma: Simple Moving Average (SMA) Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DATE         = "Date"                # role: date
const CLOSE        = "Closing Price (\$)"  # role: close
const SMA_SHORT    = "SMA 20"              # role: sma_short
const SMA_MEDIUM   = "SMA 50"              # role: sma_medium
const SMA_LONG     = "SMA 200"             # role: sma_long

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n = 300
daily_returns = 0.0004 .+ 0.013 .* randn(n)
price = 180.0 .* cumprod(1.0 .+ daily_returns)
sma(values, w) = [i < w ? NaN : mean(values[(i - w + 1):i]) for i in eachindex(values)]
df = DataFrame(
    DATE       => first(filter(d -> dayofweek(d) <= 5, Date(2024, 1, 2):Day(1):Date(2026, 1, 1)), n),
    CLOSE      => price,
    SMA_SHORT  => sma(price, 20),
    SMA_MEDIUM => sma(price, 50),
    SMA_LONG   => sma(price, 200),
)

# Plot: reads only df and the constants above
dates       = df[!, DATE]
x           = Dates.value.(dates .- first(dates))
close_price = coalesce.(df[!, CLOSE], NaN)
sma_short   = coalesce.(df[!, SMA_SHORT], NaN)
sma_medium  = coalesce.(df[!, SMA_MEDIUM], NaN)
sma_long    = coalesce.(df[!, SMA_LONG], NaN)
n_rows      = length(x)

# Crossings of the short SMA and the medium SMA, from the first row where both
# are defined; an empty table of crossings simply draws no marks.
diff_ma = sma_short .- sma_medium
first_valid = findfirst(!isnan, diff_ma)
crossovers = Tuple{Int,Symbol}[]
if first_valid !== nothing
    for i in (first_valid + 1):n_rows
        if sign(diff_ma[i]) != sign(diff_ma[i - 1])
            push!(crossovers, (i, diff_ma[i] > 0 ? :above : :below))
        end
    end
end

# Month labels at the first day of each month, with wider steps on longer axes.
first_day = first(dates)
last_day  = last(dates)
month_starts = collect(firstdayofmonth(first_day) + Month(1):Month(1):last_day)
month_step   = max(1, cld(length(month_starts), 14))
tick_dates   = month_starts[1:month_step:end]
tick_x       = Dates.value.(tick_dates .- first_day)
tick_labels  = Dates.format.(tick_dates, "u yyyy")

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "indicator-sma · julia · makie · anyplot.ai",
    titlesize          = 23,
    titlecolor         = INK,
    xlabel             = DATE,
    ylabel             = CLOSE,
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
    xticks             = (tick_x, tick_labels),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible       = false,
)

lines!(ax, x, close_price; color = IMPRINT_PALETTE[1], linewidth = 4.0, label = "Close")
lines!(ax, x, sma_short; color = IMPRINT_PALETTE[2], linewidth = 2.0, label = SMA_SHORT)
lines!(ax, x, sma_medium; color = IMPRINT_PALETTE[3], linewidth = 2.0, label = SMA_MEDIUM)
lines!(ax, x, sma_long; color = IMPRINT_PALETTE[4], linewidth = 2.5, label = SMA_LONG)

# Crossing callouts: scatter! + text! + dotted leader line.
# The label sits clear of every series' local extremum, so it never lands on a line.
margin = 0.05 * (maximum(close_price) - minimum(close_price))
for (i, kind) in crossovers
    is_above     = kind == :above
    marker_color = is_above ? IMPRINT_PALETTE[1] : IMPRINT_PALETTE[5]
    marker_glyph = is_above ? :utriangle : :dtriangle
    label_text   = is_above ? "$SMA_SHORT crosses\nabove $SMA_MEDIUM" : "$SMA_SHORT crosses\nbelow $SMA_MEDIUM"

    window = max(1, i - 15):min(n_rows, i + 15)
    local_values = vcat(close_price[window], filter(!isnan, sma_short[window]),
                        filter(!isnan, sma_medium[window]), filter(!isnan, sma_long[window]))
    label_y = is_above ? maximum(local_values) + margin : minimum(local_values) - margin

    scatter!(
        ax, [x[i]], [sma_short[i]];
        marker      = marker_glyph,
        markersize  = 22,
        color       = marker_color,
        strokecolor = INK,
        strokewidth = 1.5,
    )
    lines!(
        ax, [x[i], x[i]], [sma_short[i], label_y];
        color     = (marker_color, 0.6),
        linewidth = 1.2,
        linestyle = :dot,
    )
    text!(
        ax, x[i], label_y;
        text     = label_text,
        align    = (:center, is_above ? :bottom : :top),
        color    = INK,
        fontsize = 13,
        font     = :bold,
    )
end

axislegend(ax; position = :lt, labelcolor = INK, framevisible = false, labelsize = 13)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
