# anyplot.ai
# stock-event-flags: Stock Chart with Event Flags
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette positions 1→3 for event types; position 5 for negative reactions
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const COLOR_LOSS = colorant"#AE3030"  # 5 — matte red (negative price reaction)
const MARKERS    = [:utriangle, :diamond, :circle, :rect, :dtriangle, :star5, :hexagon, :cross]

# Columns: set these to your table's column names
const DATE        = "Date"          # role: date
const CLOSE       = "Close (USD)"   # role: close
const EVENT_DATE  = "Event date"    # role: event_date
const EVENT_TYPE  = "Event type"    # role: event_type
const EVENT_LABEL = "Event label"   # role: event_label

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
# Simulated tech stock over one year via geometric Brownian motion
n_days = 252
mu     = 0.18
sigma  = 0.28
dt     = 1.0 / 252

log_returns = (mu - 0.5 * sigma^2) * dt .+ sigma * sqrt(dt) .* randn(n_days)
closes      = 150.0 .* exp.(cumsum(log_returns))
trading_days = Date(2024, 1, 1) .+ Day.(round.(Int, (0:n_days-1) .* 365 / n_days))

# Events by trading day: (day, event type, label); the event columns are missing on the other rows
events = [
    (21,  "earnings", "Q4 Earn"),
    (63,  "dividend", "Dividend"),
    (84,  "earnings", "Q1 Earn"),
    (126, "news",     "Merger"),
    (147, "earnings", "Q2 Earn"),
    (168, "dividend", "Dividend"),
    (210, "earnings", "Q3 Earn"),
    (231, "news",     "CEO Named"),
]
pad(values) = vcat(values, fill(missing, n_days - length(values)))

df = DataFrame(
    DATE        => trading_days,
    CLOSE       => closes,
    EVENT_DATE  => pad([trading_days[day] for (day, _, _) in events]),
    EVENT_TYPE  => pad([etype for (_, etype, _) in events]),
    EVENT_LABEL => pad([label for (_, _, label) in events]),
)

# Plot: reads only df and the constants above
dates  = df[!, DATE]
prices = coalesce.(df[!, CLOSE], NaN)
n_days = length(prices)

event_rows = findall(!ismissing, df[!, EVENT_DATE])
events = [(findfirst(==(df[r, EVENT_DATE]), dates), df[r, EVENT_TYPE], df[r, EVENT_LABEL]) for r in event_rows]
filter!(e -> e[1] !== nothing, events)

# Each event type takes the next Imprint colour and marker; the first type listed is the windowed one
event_types   = unique([etype for (_, etype, _) in events])
event_colors  = Dict(t => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, t) in enumerate(event_types))
event_markers = Dict(t => MARKERS[mod1(i, length(MARKERS))] for (i, t) in enumerate(event_types))
window_type   = isempty(event_types) ? nothing : first(event_types)

# Month x-axis ticks: centre trading day of each month present in the data
months        = unique(Dates.yearmonth.(dates))
month_centers = [mean(findall(==(ym), Dates.yearmonth.(dates))) for ym in months]
month_labels  = [Dates.monthabbr(m) for (_, m) in months]

# Flag heights: alternating above the max price to avoid obscuring data
y_min   = minimum(filter(isfinite, prices))
y_max   = maximum(filter(isfinite, prices))
p_range = y_max - y_min
flag_lo = y_max + 0.12 * p_range
flag_hi = y_max + 0.27 * p_range
y_top   = y_max + 0.48 * p_range
y_bot   = y_min - 0.12 * p_range

# Post-earnings price reactions: 3-day post vs 2-day pre window
earn_days = [day for (day, etype, _) in events if etype == window_type]
reactions = Dict{Int,Float64}()
for day in earn_days
    pre  = prices[max(day - 2, 1)]
    post = prices[min(day + 3, n_days)]
    reactions[day] = (post - pre) / pre
end

# Title with length-adaptive fontsize
title_str      = "TechCorp 2024 · stock-event-flags · julia · makie · anyplot.ai"
title_fontsize = length(title_str) > 67 ? round(Int, 20 * 67.0 / length(title_str)) : 20

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(fig[1, 1];
    title             = title_str,
    titlesize         = title_fontsize,
    titlecolor        = INK,
    xlabel            = "Month ($(Dates.year(first(dates))))",
    ylabel            = "Share Price (USD)",
    xlabelcolor       = INK,
    xlabelsize        = 14,
    ylabelcolor       = INK,
    ylabelsize        = 14,
    xticklabelcolor   = INK_SOFT,
    xticklabelsize    = 12,
    yticklabelcolor   = INK_SOFT,
    yticklabelsize    = 12,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks            = (month_centers, month_labels),
)

# Earnings blackout windows (±5 trading days — clearly visible to guide reader to earnings dates)
for (day, etype, _) in events
    if etype == window_type
        poly!(ax, Rect2f(day - 5.0, y_bot, 10.0, y_top - y_bot);
              color       = RGBAf(event_colors[etype].r, event_colors[etype].g, event_colors[etype].b, 0.12),
              strokewidth = 0)
    end
end

# Area fill under price line — creates visual mass for the data layer, recedes behind event flags
band!(ax, 1:n_days, fill(y_bot, n_days), prices;
      color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.10))

# Stock price line (thinner so event flags dominate the visual hierarchy)
lines!(ax, 1:n_days, prices;
       color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.9), linewidth = 1.2)

# Event flags: dashed connector + price dot + flag marker + label
for (i, (day, etype, label)) in enumerate(events)
    col    = event_colors[etype]
    mkr    = event_markers[etype]
    price  = prices[day]
    flag_y = isodd(i) ? flag_hi : flag_lo

    lines!(ax, [day, day], [price, flag_y]; color = col, linewidth = 1.3, linestyle = :dash)
    scatter!(ax, [day], [price]; color = col, markersize = 8,  strokewidth = 0)
    scatter!(ax, [day], [flag_y]; color = col, marker = mkr, markersize = 17, strokewidth = 0)
    text!(ax, label;
          position = (Float64(day), flag_y + 0.04 * p_range),
          align    = (:center, :bottom),
          fontsize = 12,
          color    = INK)

    # Earnings reaction annotation: green/red % shows how the market responded
    if etype == window_type
        pct     = reactions[day]
        pct_str = (pct >= 0 ? "+" : "") * string(round(pct * 100; digits = 1)) * "%"
        local_low = minimum(prices[max(day - 7, 1):min(day + 7, n_days)])
        ann_y     = max(min(price, local_low) - 0.03 * p_range, y_bot + 0.02 * p_range)
        text!(ax, pct_str;
              position = (Float64(day), ann_y),
              align    = (:center, :top),
              fontsize = 12,
              color    = pct >= 0 ? event_colors[etype] : COLOR_LOSS)
    end
end

ylims!(ax, y_bot, y_top)
xlims!(ax, 0, n_days + 2)

# Legend
axislegend(ax,
    [MarkerElement(color = event_colors[t], marker = event_markers[t], markersize = 14, strokewidth = 0) for t in event_types],
    [titlecase(t) for t in event_types];
    position        = :lb,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK,
    fontsize        = 11,
    patchsize       = (14.0f0, 14.0f0),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
