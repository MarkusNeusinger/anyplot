# anyplot.ai
# candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 89/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Dates
using Printf
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: green for up days, matte red for down days (finance semantic), blue for the profile
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const UP_COLOR = IMPRINT_PALETTE[1]
const DOWN_COLOR = IMPRINT_PALETTE[5]
const PROFILE_COLOR = IMPRINT_PALETTE[3]

# Constants
const N_BINS = 30              # equal-height price bins from the lowest low to the highest high
const VALUE_AREA_SHARE = 0.70  # the value area grows until it holds this share of the volume
const PRICE_UNIT = "USD"

# Columns: set these to your table's column names
const DATE = "Date"                # role: date
const OPEN = "Open (USD)"          # role: open
const HIGH = "High (USD)"          # role: high
const LOW = "Low (USD)"            # role: low
const CLOSE = "Close (USD)"        # role: close
const VOLUME = "Volume (shares)"   # role: volume

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
# An invented cloud-software share over 90 trading days: a rally, a sideways range, a sharp breakout
Random.seed!(42)
days = filter(d -> dayofweek(d) <= 5, Date(2024, 3, 4):Day(1):Date(2024, 8, 30))[1:90]
drift = vcat(fill(0.0045, 25), fill(0.0, 35), fill(0.028, 7), fill(-0.0012, 23))
noise = vcat(fill(0.012, 25), fill(0.009, 35), fill(0.015, 7), fill(0.013, 23))
closes = 84.0 .* cumprod(1 .+ drift .+ noise .* randn(90))
opens = vcat(83.6, closes[1:end-1] .* (1 .+ 0.004 .* randn(89)))
highs = max.(opens, closes) .* (1 .+ 0.008 .* abs.(randn(90)))
lows = min.(opens, closes) .* (1 .- 0.008 .* abs.(randn(90)))
moves = abs.(closes .- opens) ./ opens
volumes = round.(1.4e6 .* (1 .+ 25 .* moves) .* exp.(0.25 .* randn(90)) .* vcat(ones(60), fill(1.8, 7), ones(23)))
df = DataFrame(
    DATE => days,
    OPEN => round.(opens; digits = 2),
    HIGH => round.(highs; digits = 2),
    LOW => round.(lows; digits = 2),
    CLOSE => round.(closes; digits = 2),
    VOLUME => volumes,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DATE, OPEN, HIGH, LOW, CLOSE, VOLUME])
n_days = nrow(rows)
x = 1:n_days
is_up = rows[!, CLOSE] .>= rows[!, OPEN]
candle_colors = [up ? UP_COLOR : DOWN_COLOR for up in is_up]

# Volume by price: each day's volume spread evenly from its low to its high
price_lo = minimum(rows[!, LOW])
price_hi = maximum(rows[!, HIGH])
edges = range(price_lo, price_hi; length = N_BINS + 1)
bin_height = step(edges)
centers = edges[1:end-1] .+ bin_height / 2
profile = zeros(N_BINS)
for (lo, hi, vol) in zip(rows[!, LOW], rows[!, HIGH], rows[!, VOLUME])
    if hi > lo
        for b in 1:N_BINS
            overlap = min(hi, edges[b+1]) - max(lo, edges[b])
            overlap > 0 && (profile[b] += vol * overlap / (hi - lo))
        end
    else
        profile[clamp(searchsortedlast(edges, lo), 1, N_BINS)] += vol
    end
end

# Point of control: largest bin; a tie goes to the bin nearest the middle of the range, then the lower one
total_volume = sum(profile)
range_mid = (price_lo + price_hi) / 2
poc = argmin(b -> (abs(centers[b] - range_mid), b), findall(==(maximum(profile)), profile))

# Value area: grow from the POC by the larger neighbour; a tie goes to the nearer, then the upper one
va_lo, va_hi = poc, poc
va_volume = profile[poc]
while va_volume < VALUE_AREA_SHARE * total_volume && (va_lo > 1 || va_hi < N_BINS)
    below = va_lo > 1 ? profile[va_lo-1] : -Inf
    above = va_hi < N_BINS ? profile[va_hi+1] : -Inf
    take_above = above > below || (above == below && (va_hi + 1 - poc) <= (poc - va_lo + 1))
    if take_above
        global va_hi += 1
        global va_volume += profile[va_hi]
    else
        global va_lo -= 1
        global va_volume += profile[va_lo]
    end
end
va_pct = 100 * va_volume / total_volume
in_va = [va_lo <= b <= va_hi for b in 1:N_BINS]

# Figure layout: title, candles + profile strip on one price axis, legend
title = "Cirrolane Software share, daily · candlestick-volume-profile · julia · makie · anyplot.ai"
title_size = round(Int, 20 * min(1.0, 67 / length(title)))
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
Label(fig[1, 1:2], title; fontsize = title_size, color = INK, font = :bold, tellwidth = false)

axis_style = (
    backgroundcolor = PAGE_BG,
    xlabelcolor = INK, ylabelcolor = INK,
    xlabelsize = 14, ylabelsize = 14,
    xticklabelsize = 12, yticklabelsize = 12,
    xticklabelcolor = INK_SOFT, yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT, ytickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    topspinevisible = false, rightspinevisible = false,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

tick_step = max(1, ceil(Int, n_days / 9))
tick_idx = 1:tick_step:n_days
ax = Axis(
    fig[2, 1];
    axis_style...,
    xlabel = DATE,
    ylabel = "Share price ($PRICE_UNIT)",
    xticks = (collect(tick_idx), Dates.format.(rows[tick_idx, DATE], "u d")),
)
ax_profile = Axis(
    fig[2, 2];
    axis_style...,
    xlabel = "Volume at price (million shares)",
    yticklabelsvisible = false,
    yticksvisible = false,
    xtickformat = vs -> [@sprintf("%.0f", v / 1e6) for v in vs],
)
linkyaxes!(ax, ax_profile)
colsize!(fig.layout, 2, Relative(0.36))
colgap!(fig.layout, 1, 18)

# Candles: wick from low to high, body from open to close
linesegments!(
    ax,
    vec(permutedims(hcat(Point2f.(x, rows[!, LOW]), Point2f.(x, rows[!, HIGH]))));
    color = repeat(candle_colors; inner = 2),
    linewidth = 1.6,
)
barplot!(ax, x, rows[!, CLOSE]; fillto = rows[!, OPEN], width = 0.7, gap = 0, color = candle_colors)

# Point-of-control line across the candles
poc_price = centers[poc]
hlines!(ax, [poc_price]; color = INK, linewidth = 1.6, linestyle = :dash)

# Volume profile: each bar covers exactly its bin; empty bins stay without a bar
filled = findall(>(0), profile)
bar_colors = [RGBAf(PROFILE_COLOR.r, PROFILE_COLOR.g, PROFILE_COLOR.b, in_va[b] ? 0.85 : 0.40) for b in filled]
barplot!(
    ax_profile, centers[filled], profile[filled];
    direction = :x, width = bin_height, gap = 0,
    color = bar_colors, strokecolor = PAGE_BG, strokewidth = 0.8,
)
barplot!(
    ax_profile, [poc_price], [profile[poc]];
    direction = :x, width = bin_height, gap = 0,
    color = PROFILE_COLOR, strokecolor = INK, strokewidth = 2.2,
)
text!(
    ax_profile, profile[poc], poc_price;
    text = @sprintf("POC %.2f %s", poc_price, PRICE_UNIT),
    align = (:left, :center), offset = (10, 0),
    fontsize = 14, font = :bold, color = INK,
)

pad = 0.02 * (price_hi - price_lo)
ylims!(ax, price_lo - pad, price_hi + pad)
xlims!(ax, 0.2, n_days + 0.8)
xlims!(ax_profile, 0, maximum(profile) * 1.45)

# Legend
legend_entries = [
    PolyElement(color = UP_COLOR),
    PolyElement(color = DOWN_COLOR),
    PolyElement(color = RGBAf(PROFILE_COLOR.r, PROFILE_COLOR.g, PROFILE_COLOR.b, 0.85)),
    PolyElement(color = RGBAf(PROFILE_COLOR.r, PROFILE_COLOR.g, PROFILE_COLOR.b, 0.40)),
    [PolyElement(color = PROFILE_COLOR, strokecolor = INK, strokewidth = 2.2),
     LineElement(color = INK, linestyle = :dash, linewidth = 1.6)],
]
legend_labels = [
    "Up day (close ≥ open)",
    "Down day",
    @sprintf("Value area: %.1f %% of volume", va_pct),
    "Outside value area",
    "Point of control",
]
Legend(
    fig[3, 1:2], legend_entries, legend_labels;
    orientation = :horizontal, framevisible = false,
    labelsize = 13, labelcolor = INK, backgroundcolor = PAGE_BG,
    tellheight = true, tellwidth = false,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
