# anyplot.ai
# indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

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

# Imprint palette — 8 hues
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

# Standard Ichimoku parameters
const TENKAN_LEN = 9
const KIJUN_LEN  = 26
const SPAN_B_LEN = 52
const SHIFT      = 26  # displacement of the spans (ahead) and the Chikou span (behind)

# Columns: set these to your table's column names
const PERIOD = "Period (days)"   # role: date
const OPEN   = "Open"            # role: open
const HIGH   = "High"            # role: high
const LOW    = "Low"             # role: low
const CLOSE  = "Close"           # role: close
const TENKAN = "Tenkan-sen"      # role: tenkan_sen
const KIJUN  = "Kijun-sen"       # role: kijun_sen
const SPAN_A = "Senkou Span A"   # role: senkou_span_a
const SPAN_B = "Senkou Span B"   # role: senkou_span_b
const CHIKOU = "Chikou Span"     # role: chikou_span

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n          = 180
phase_up   = cumsum(randn(120) .* 1.2 .+ 0.22)
phase_down = cumsum(randn(60)  .* 1.2 .- 0.38)
mid_prices = vcat(phase_up, phase_down) .+ 100.0

open_px  = mid_prices .+ randn(n) .* 0.35
close_px = mid_prices .+ randn(n) .* 0.35
high_px  = max.(open_px, close_px) .+ abs.(randn(n) .* 0.65)
low_px   = min.(open_px, close_px) .- abs.(randn(n) .* 0.65)

mid_range(len, i) = (maximum(high_px[max(1, i - len + 1):i]) + minimum(low_px[max(1, i - len + 1):i])) / 2
tenkan_px = [mid_range(TENKAN_LEN, i) for i in 1:n]
kijun_px  = [mid_range(KIJUN_LEN, i) for i in 1:n]
span_b_px = [mid_range(SPAN_B_LEN, i) for i in 1:n]
chikou_px = [i + SHIFT <= n ? close_px[i + SHIFT] : NaN for i in 1:n]

df = DataFrame(
    PERIOD => Float64.(1:n),
    OPEN   => open_px,
    HIGH   => high_px,
    LOW    => low_px,
    CLOSE  => close_px,
    TENKAN => tenkan_px,
    KIJUN  => kijun_px,
    SPAN_A => (tenkan_px .+ kijun_px) ./ 2,
    SPAN_B => span_b_px,
    CHIKOU => chikou_px,
)

# Plot: reads only df and the constants above
xs       = Float64.(coalesce.(df[!, PERIOD], NaN))
cloud_x  = xs .+ SHIFT                       # spans are drawn 26 periods ahead
span_a   = Float64.(coalesce.(df[!, SPAN_A], NaN))
span_b   = Float64.(coalesce.(df[!, SPAN_B], NaN))
opens    = Float64.(coalesce.(df[!, OPEN], NaN))
closes   = Float64.(coalesce.(df[!, CLOSE], NaN))
trans_x  = xs[argmax(replace(closes, NaN => -Inf))]               # price peak: trend turns from up to down

title_str = "indicator-ichimoku · julia · makie · anyplot.ai"
title_sz  = Int(round(20 * min(1.0, 67 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_sz,
    titlecolor        = INK,
    xlabel            = PERIOD,
    ylabel            = "Price (USD)",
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
    xticksvisible     = false,
    yticksvisible     = false,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

# Kumo (cloud) — drawn first so it sits behind the price data
bull    = span_a .> span_b
sa_bull = copy(span_a); sa_bull[.!bull] .= NaN
sb_bull = copy(span_b); sb_bull[.!bull] .= NaN
band!(ax, cloud_x, sb_bull, sa_bull; color = (IMPRINT_PALETTE[1], 0.22))

bear    = span_b .> span_a
sa_bear = copy(span_a); sa_bear[.!bear] .= NaN
sb_bear = copy(span_b); sb_bear[.!bear] .= NaN
band!(ax, cloud_x, sa_bear, sb_bear; color = (IMPRINT_PALETTE[5], 0.22))

# Cloud boundary lines
lines!(ax, cloud_x, span_a; color = IMPRINT_PALETTE[1], linewidth = 1.5, linestyle = :dash)
lines!(ax, cloud_x, span_b; color = IMPRINT_PALETTE[5], linewidth = 1.5, linestyle = :dash)

# Candlestick wicks
wick_xs = repeat(xs; inner = 2)
wick_ys = vec(permutedims(hcat(df[!, LOW], df[!, HIGH])))
linesegments!(ax, wick_xs, wick_ys;
    color     = RGBAf(INK.r, INK.g, INK.b, 0.40),
    linewidth = 0.7,
)

# Candlestick bodies — semantic colours: up = green, down = red
bw     = 0.55
min_ht = 0.05
up_idx = findall(closes .>= opens)
dn_idx = findall(closes .<  opens)

body(i) = Rect2f(xs[i] - bw / 2, min(opens[i], closes[i]), bw, max(min_ht, abs(closes[i] - opens[i])))
isempty(up_idx) || poly!(ax, body.(up_idx); color = (IMPRINT_PALETTE[1], 0.85))
isempty(dn_idx) || poly!(ax, body.(dn_idx); color = (IMPRINT_PALETTE[5], 0.85))

# Ichimoku indicator lines
lines!(ax, xs, coalesce.(df[!, TENKAN], NaN); color = IMPRINT_PALETTE[2], linewidth = 1.8)
lines!(ax, xs, coalesce.(df[!, KIJUN], NaN);  color = IMPRINT_PALETTE[3], linewidth = 1.8)
lines!(ax, xs, coalesce.(df[!, CHIKOU], NaN); color = IMPRINT_PALETTE[4], linewidth = 1.8, linestyle = :dot)

# Trend reversal at the price peak
y_hi = maximum(skipmissing(df[!, HIGH]))
y_lo = minimum(skipmissing(df[!, LOW]))
vlines!(ax, [trans_x]; color = RGBAf(INK.r, INK.g, INK.b, 0.25), linewidth = 1.2, linestyle = :dash)
text!(ax, [trans_x + 1.5], [y_lo + (y_hi - y_lo) * 0.95];
    text = ["Trend reversal"], color = INK_SOFT, fontsize = 12, align = (:left, :top))

# Legend
legend_elems = [
    LineElement(color = IMPRINT_PALETTE[2], linewidth = 2.5),
    LineElement(color = IMPRINT_PALETTE[3], linewidth = 2.5),
    LineElement(color = IMPRINT_PALETTE[4], linewidth = 2.5, linestyle = :dot),
    LineElement(color = IMPRINT_PALETTE[1], linewidth = 2.5, linestyle = :dash),
    LineElement(color = IMPRINT_PALETTE[5], linewidth = 2.5, linestyle = :dash),
    PolyElement(color = (IMPRINT_PALETTE[1], 0.45)),
    PolyElement(color = (IMPRINT_PALETTE[5], 0.45)),
]
legend_labels = [
    "$TENKAN ($TENKAN_LEN)",
    "$KIJUN ($KIJUN_LEN)",
    "$CHIKOU (−$SHIFT)",
    "$SPAN_A (+$SHIFT)",
    "$SPAN_B (+$SHIFT)",
    "Kumo Bullish",
    "Kumo Bearish",
]

Legend(fig[1, 2], legend_elems, legend_labels;
    framevisible    = false,
    labelcolor      = INK,
    backgroundcolor = PAGE_BG,
    patchsize       = (28, 12),
    labelsize       = 12,
)

colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
