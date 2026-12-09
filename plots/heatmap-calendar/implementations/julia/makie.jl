# anyplot.ai
# heatmap-calendar: Basic Calendar Heatmap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (cells that fill the plot), per theme.
# Daily commit counts are single-polarity magnitude, so imprint_seq applies.
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])
# Faint neutral for calendar cells without data.
const EMPTY_CELL  = RGBAf(INK.r, INK.g, INK.b, 0.06)

# Columns: set these to your table's column names
const DATE    = "Date"           # role: date
const COMMITS = "Daily commits"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("commits.csv", DataFrame)
Random.seed!(42)
dates   = collect(Date(2025, 1, 1):Day(1):Date(2025, 12, 31))
commits = Int[]
for d in dates
    weekday_base = dayofweek(d) <= 5 ? 6.0 : 0.5             # weekdays busy, weekends quiet
    yearly_trend = 10.0 * (dayofyear(d) / 365)               # activity grows over the year
    seasonal     = 5.0 * sin(2π * (dayofyear(d) - 80) / 365) # spring/autumn peaks
    count        = round(Int, max(0.0, weekday_base + yearly_trend + seasonal + randn() * 2.5))
    rand() < 0.08 && (count = 0)                             # occasional rest day
    push!(commits, count)
end
df = DataFrame(DATE => dates, COMMITS => commits)

# Plot: reads only df and the constants above
start_date = minimum(df[!, DATE])
end_date   = maximum(df[!, DATE])
vmax       = maximum(skipmissing(df[!, COMMITS]))
value_of   = Dict(zip(df[!, DATE], df[!, COMMITS]))

# Calendar grid geometry: columns = weeks, rows = weekdays (Mon..Sun).
first_monday = start_date - Day(dayofweek(start_date) - 1)
n_weeks      = div((end_date - first_monday).value, 7) + 1

cell_rects  = Rect2f[]
cell_colors = RGBAf[]
pad = 0.09
for week in 0:(n_weeks - 1), row in 1:7
    day = first_monday + Day(week * 7 + (row - 1))
    push!(cell_rects, Rect2f(week - 0.5 + pad, row - 0.5 + pad, 1 - 2pad, 1 - 2pad))
    value = get(value_of, day, missing)
    if ismissing(value)
        push!(cell_colors, EMPTY_CELL)
    else
        push!(cell_colors, RGBAf(get(IMPRINT_SEQ, value / vmax)))
    end
end

# Month labels sit at the week holding each month's first day (shown along the top).
months          = unique(firstdayofmonth.(df[!, DATE]))
month_positions = [div((max(m, start_date) - first_monday).value, 7) for m in months]
month_labels    = [monthabbr(m) for m in months]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 16,
    backgroundcolor = PAGE_BG,
    figure_padding  = (44, 44, 30, 30),
)

# Flexible spacer rows above (row 1) and below (row 4) the fixed calendar (row 2)
# and legend (row 3) center the whole block, filling the 16:9 canvas evenly.
Box(fig[1, 1]; color = :transparent, strokewidth = 0, tellheight = false)

ax = Axis(
    fig[2, 1];
    title              = "heatmap-calendar · julia · makie · anyplot.ai",
    titlesize          = 26,
    titlecolor         = INK,
    titlegap           = 16,
    backgroundcolor    = PAGE_BG,
    yreversed          = true,                  # Monday at the top row
    xaxisposition      = :top,
    xticks             = (month_positions, month_labels),
    yticks             = (1:7, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
    xticklabelsize     = 19,
    yticklabelsize     = 19,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticksvisible      = false,
    yticksvisible      = false,
    xgridvisible       = false,
    ygridvisible       = false,
)
hidespines!(ax)

poly!(ax, cell_rects; color = cell_colors, strokewidth = 0)

xlims!(ax, -0.7, n_weeks - 0.3)
ylims!(ax, 7.7, 0.3)

# Sequential legend for value interpretation.
Colorbar(
    fig[3, 1];
    colormap       = IMPRINT_SEQ,
    limits         = (0, vmax),
    vertical       = false,
    flipaxis       = false,
    label          = COMMITS,
    labelcolor     = INK,
    labelsize      = 18,
    ticklabelcolor = INK_SOFT,
    ticklabelsize  = 15,
    tickcolor      = INK_SOFT,
    width          = Relative(0.4),
    height         = 18,
)

Box(fig[4, 1]; color = :transparent, strokewidth = 0, tellheight = false)

# Fixed content-row heights (stretched, taller-than-wide cells) keep the calendar
# and legend adjacent; the flexible spacers absorb the rest, so no empty mid-band.
rowsize!(fig.layout, 2, Fixed(560))
rowsize!(fig.layout, 3, Fixed(40))
rowgap!(fig.layout, 16)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
