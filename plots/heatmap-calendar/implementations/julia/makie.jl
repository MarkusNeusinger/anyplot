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
# Passenger counts are single-polarity magnitude, so imprint_seq applies.
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])
# Pale neutral tile for zero days (no sailing), apart from the ramp's low end.
const ZERO_CELL   = THEME == "light" ? colorant"#D6D3C6" : colorant"#5C5B55"
# Faint neutral for days inside the period whose value is missing.
const EMPTY_CELL  = RGBAf(INK.r, INK.g, INK.b, 0.06)

# Columns: set these to your table's column names
const DATE       = "Date"                       # role: date
const PASSENGERS = "Ferry passengers per day"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("ferry.csv", DataFrame)
Random.seed!(42)
dates      = collect(Date(2024, 1, 1):Day(1):Date(2025, 12, 31))
passengers = Int[]
for d in dates
    summer  = (0.5 - 0.5 * cos(2π * (dayofyear(d) - 20) / 366))^1.6   # peak in July and August
    weekend = dayofweek(d) >= 5 ? 1.3 : 1.0                          # busier Friday to Sunday
    level   = (350 + 2250 * summer) * weekend * (1 + 0.12 * randn())
    push!(passengers, clamp(round(Int, level), 60, 3400))
end
for y in unique(year.(dates))                                         # about 13 storm days a year, October to March
    storm_pool = [i for i in eachindex(dates) if year(dates[i]) == y && (month(dates[i]) >= 10 || month(dates[i]) <= 3)]
    passengers[shuffle(storm_pool)[1:13]] .= 0
end
df = DataFrame(DATE => dates, PASSENGERS => passengers)

# Plot: reads only df and the constants above
years    = sort(unique(year.(df[!, DATE])))
value_of = Dict(zip(df[!, DATE], df[!, PASSENGERS]))
vmax     = maximum(skipmissing(df[!, PASSENGERS]))
vscale   = vmax > 0 ? Float64(vmax) : 1.0                            # an all-zero table still gets a scale
tick_step   = 10.0^floor(log10(vscale))
tick_values = collect(0.0:tick_step:vscale)
tick_labels = [isinteger(v) ? string(Int(v)) : string(round(v; digits = 4)) for v in tick_values]

# Calendar grid geometry per year: columns = Monday-to-Sunday weeks, rows = weekdays.
year_first   = [minimum(d for d in df[!, DATE] if year(d) == y) for y in years]
year_last    = [maximum(d for d in df[!, DATE] if year(d) == y) for y in years]
first_monday = [d - Day(dayofweek(d) - 1) for d in year_first]
n_weeks      = [div((year_last[i] - first_monday[i]).value, 7) + 1 for i in eachindex(years)]
n_cols       = maximum(n_weeks)

# Square tiles as large as the width allows, smaller when more years must fit the height.
canvas_w, canvas_h = 1600, 900
tile = min((canvas_w - 88 - 80) / n_cols, (canvas_h - 60 - 60 - 100 - 112 * length(years)) / (7 * length(years)))
pad  = 0.09

fig = Figure(
    size            = (canvas_w, canvas_h),
    fontsize        = 16,
    backgroundcolor = PAGE_BG,
    figure_padding  = (44, 44, 30, 30),
)

# Flexible spacers above and below center the calendars and the key on the canvas.
Box(fig[1, 1]; color = :transparent, strokewidth = 0, tellheight = false)
Label(
    fig[2, 1],
    "heatmap-calendar · julia · makie · anyplot.ai";
    fontsize   = 26,
    font       = :bold,
    color      = INK,
    tellwidth  = false,
    padding    = (0, 0, 0, 14),
)

for (i, y) in enumerate(years)
    rects  = Rect2f[]
    colors = RGBAf[]
    for week in 0:(n_cols - 1), row in 1:7
        day = first_monday[i] + Day(week * 7 + (row - 1))
        (day < year_first[i] || day > year_last[i]) && continue      # days outside the data stay blank
        push!(rects, Rect2f(week - 0.5 + pad, row - 0.5 + pad, 1 - 2pad, 1 - 2pad))
        value = get(value_of, day, missing)
        if ismissing(value)
            push!(colors, EMPTY_CELL)
        elseif value == 0
            push!(colors, ZERO_CELL)
        else
            push!(colors, RGBAf(get(IMPRINT_SEQ, value / vscale)))
        end
    end

    # Month names over the week column holding each month's first day.
    months          = unique(firstdayofmonth.(year_first[i]:Day(1):year_last[i]))
    month_positions = [div((max(m, year_first[i]) - first_monday[i]).value, 7) for m in months]
    month_labels    = [monthabbr(m) for m in months]

    ax = Axis(
        fig[2 + i, 1];
        title           = string(y),
        titlesize       = 26,
        titlefont       = :bold,
        titlecolor      = INK,
        titlealign      = :left,
        titlegap        = 8,
        backgroundcolor = PAGE_BG,
        width           = n_cols * tile,
        height          = 7 * tile,
        yreversed       = true,                  # Monday at the top row
        xaxisposition   = :top,
        xticks          = (month_positions, month_labels),
        yticks          = (1:7, ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
        xticklabelsize  = 19,
        yticklabelsize  = 17,
        xticklabelcolor = INK_SOFT,
        yticklabelcolor = INK_SOFT,
        xticksvisible   = false,
        yticksvisible   = false,
        xgridvisible    = false,
        ygridvisible    = false,
    )
    hidespines!(ax)
    poly!(ax, rects; color = colors, strokewidth = 0)
    xlims!(ax, -0.5, n_cols - 0.5)
    ylims!(ax, 7.5, 0.5)
end

# Key: framed color bar for the ramp, and the zero tile beside it.
key = GridLayout(fig[3 + length(years), 1]; tellwidth = false)
Colorbar(
    key[1, 1];
    colormap         = IMPRINT_SEQ,
    limits           = (0, vscale),
    ticks            = (tick_values, tick_labels),
    vertical         = false,
    flipaxis         = false,
    label            = PASSENGERS,
    labelcolor       = INK,
    labelsize        = 18,
    ticklabelcolor   = INK_SOFT,
    ticklabelsize    = 17,
    tickcolor        = INK_SOFT,
    leftspinecolor   = INK_SOFT,
    rightspinecolor  = INK_SOFT,
    topspinecolor    = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    spinewidth       = 1.5,
    width            = 560,
    height           = 22,
)
Legend(
    key[1, 2],
    [PolyElement(color = ZERO_CELL, strokewidth = 0)],
    ["0 (storm, no sailing)"];
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 18,
    patchsize    = (30, 30),
    valign       = :top,
    tellheight   = false,
)
colgap!(key, 40)

Box(fig[4 + length(years), 1]; color = :transparent, strokewidth = 0, tellheight = false)
rowgap!(fig.layout, 12)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
