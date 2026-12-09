# anyplot.ai
# spiral-timeseries: Spiral Time Series Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint continuous ramp for marks (colored lines on the page), stops per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants
const R_INNER = 0.35        # radius of the spiral's first point
const R_PER_CYCLE = 0.155   # radial spacing between revolutions (Archimedean)

# Columns: set these to your table's column names
const DATE = "Date"                           # role: date
const SALES = "Daily sales (USD thousands)"   # role: value
const CYCLE_PERIOD = "Cycle period"           # role: cycle_period

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
Random.seed!(42)
dates = collect(Date(2021, 1, 1):Day(1):Date(2024, 12, 31))
n_days = length(dates)
t_year = (year.(dates) .- 2021) .+ (dayofyear.(dates) .- 1) ./ daysinyear.(dates)
doy = dayofyear.(dates)
trend = 1.0 .+ 0.05 .* t_year
weekly_pattern = 0.10 .* sin.(2π .* (0:(n_days-1)) ./ 7)
holiday_peak = 0.65 .* exp.(-((doy .- 350) .^ 2) ./ (2 * 16^2))
back_to_school = 0.20 .* exp.(-((doy .- 240) .^ 2) ./ (2 * 20^2))
sales = 40.0 .* trend .* (1.0 .+ holiday_peak .+ back_to_school .+ weekly_pattern) .+ 3.0 .* randn(n_days)
df = DataFrame(DATE => dates, SALES => max.(sales, 5.0), CYCLE_PERIOD => fill("year", n_days))

# Plot: reads only df and the constants above
first_year = year(minimum(df[!, DATE]))
n_cycles = year(maximum(df[!, DATE])) - first_year + 1
cycle_pos = (year.(df[!, DATE]) .- first_year) .+
            (dayofyear.(df[!, DATE]) .- 1) ./ daysinyear.(df[!, DATE])
theta = 2π .* cycle_pos
radius = R_INNER .+ R_PER_CYCLE .* cycle_pos
phi = theta .+ π / 2                      # each cycle starts at the top
x = radius .* cos.(phi)
y = radius .* sin.(phi)
values = coalesce.(df[!, SALES], NaN)
r_outer = maximum(radius) + 0.05
lim = r_outer + 0.17

fig = Figure(size=(1200, 1200), fontsize=14, backgroundcolor=PAGE_BG)

ax = Axis(
    fig[1, 1];
    title="spiral-timeseries · julia · makie · anyplot.ai",
    titlesize=20,
    titlecolor=INK,
    backgroundcolor=PAGE_BG,
    aspect=DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -lim, lim, -lim, lim)

# Radial grid lines at month boundaries, each labeled around the rim
for m in 1:12
    ref = Date(2023, m, 1)
    ang = 2π * (dayofyear(ref) - 1) / 365 + π / 2
    lines!(
        ax,
        [R_INNER * cos(ang), r_outer * cos(ang)],
        [R_INNER * sin(ang), r_outer * sin(ang)];
        color=(INK_SOFT, 0.25),
        linewidth=1,
    )
    mid = 2π * (dayofyear(ref) - 1 + daysinmonth(ref) / 2) / 365 + π / 2
    text!(
        ax,
        (r_outer + 0.09) * cos(mid),
        (r_outer + 0.09) * sin(mid);
        text=monthabbr(m),
        color=INK_SOFT,
        fontsize=14,
        align=(:center, :center),
    )
end

# Spiral line: color encodes daily sales. The range is clamped to the 5th-95th
# percentile so day-to-day variation stays visible next to the yearly spike.
color_range = (quantile(filter(!isnan, values), 0.05), quantile(filter(!isnan, values), 0.95))
lines!(
    ax, x, y;
    color=values,
    colormap=ANYPLOT_SEQ_MARKS,
    colorrange=color_range,
    linewidth=3.5,
)

# Label the start of each yearly cycle
for cycle in 0:(n_cycles-1)
    text!(
        ax,
        0.0,
        R_INNER + R_PER_CYCLE * cycle - 0.045;
        text=string(first_year + cycle),
        color=INK,
        fontsize=14,
        align=(:center, :center),
    )
end

Colorbar(
    fig[1, 2],
    limits=color_range,
    colormap=ANYPLOT_SEQ_MARKS,
    label=SALES,
    labelcolor=INK,
    ticklabelcolor=INK_SOFT,
    width=18,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit=2)
