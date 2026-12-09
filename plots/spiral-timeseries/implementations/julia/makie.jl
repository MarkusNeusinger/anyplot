# anyplot.ai
# spiral-timeseries: Spiral Time Series Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random
using Statistics

# --- Theme tokens (Imprint palette) -------------------------------------------
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Sequential Imprint ramp for colored marks (lines on the page), per theme
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const DATE = "Date"                             # role: date
const SALES = "Daily sales (USD thousands)"     # role: value
const CYCLE_PERIOD = "Cycle period"             # role: cycle_period

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
Random.seed!(42)
dates = Date(2021, 1, 1) .+ Day.(0:(4 * 365 - 1))
t = 0:(length(dates) - 1)
doy = dayofyear.(dates)
trend = 1.0 .+ 0.05 .* (t ./ 365)
weekly_pattern = 0.10 .* sin.(2π .* t ./ 7)
holiday_peak = 0.65 .* exp.(-((doy .- 350) .^ 2) ./ (2 * 16^2))
back_to_school = 0.20 .* exp.(-((doy .- 240) .^ 2) ./ (2 * 20^2))
daily_sales = 40.0 .* trend .* (1.0 .+ holiday_peak .+ back_to_school .+ weekly_pattern) .+ 3.0 .* randn(length(dates))
df = DataFrame(DATE => dates, SALES => max.(daily_sales, 5.0), CYCLE_PERIOD => fill("year", length(dates)))

# Plot: reads only df and the constants above
years = year.(df[!, DATE])
first_year = minimum(years)
n_years = maximum(years) - first_year + 1
cycle_fraction = (dayofyear.(df[!, DATE]) .- 1) ./ daysinyear.(df[!, DATE])
theta = 2π .* ((years .- first_year) .+ cycle_fraction)   # one revolution per year, increasing
r_inner = 0.35
r_growth_per_cycle = 0.62 / n_years
radius = r_inner .+ r_growth_per_cycle .* (theta ./ 2π)   # Archimedean: constant spacing

phi = theta .+ π / 2                                      # each cycle starts at the top
x = radius .* cos.(phi)
y = radius .* sin.(phi)

fig = Figure(size=(1200, 1200), fontsize=14, backgroundcolor=PAGE_BG)

r_outer = maximum(radius) + 0.05
r_label = r_outer + 0.09
ax = Axis(
    fig[1, 1];
    title="spiral-timeseries · julia · makie · anyplot.ai",
    titlesize=24,
    titlecolor=INK,
    backgroundcolor=PAGE_BG,
    aspect=DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -(r_label + 0.07), r_label + 0.07, -(r_label + 0.07), r_label + 0.07)

# Radial grid lines at month starts, month names around the rim
year_one = Date(first_year, 1, 1)
for m in 1:12
    start_pos = (dayofyear(Date(first_year, m, 1)) - 1) / daysinyear(year_one)
    stop_pos = m == 12 ? 1.0 : (dayofyear(Date(first_year, m + 1, 1)) - 1) / daysinyear(year_one)
    ang = 2π * start_pos + π / 2
    lines!(
        ax,
        [r_inner * cos(ang), r_outer * cos(ang)],
        [r_inner * sin(ang), r_outer * sin(ang)];
        color=(INK_SOFT, 0.3),
        linewidth=1.5,
    )
    mid = 2π * (start_pos + stop_pos) / 2 + π / 2
    text!(
        ax,
        r_label * cos(mid),
        r_label * sin(mid);
        text=monthabbr(m),
        color=INK_SOFT,
        fontsize=16,
        align=(:center, :center),
    )
end

# Spiral line: color encodes daily sales. The range is clamped to the 5th-95th
# percentile so day-to-day variation is not washed out by the yearly holiday spike.
sales = coalesce.(df[!, SALES], NaN)
known_sales = filter(!isnan, sales)
color_range = (quantile(known_sales, 0.05), quantile(known_sales, 0.95))
lines!(ax, x, y; color=sales, colormap=IMPRINT_SEQ, colorrange=color_range, linewidth=4)

# Label the start of each yearly cycle
for cycle in 0:(n_years - 1)
    text!(
        ax,
        0.0,
        r_inner + r_growth_per_cycle * cycle - 0.045;
        text="Year $(first_year + cycle)",
        color=INK,
        fontsize=15,
        align=(:center, :center),
    )
end

Colorbar(
    fig[1, 2],
    limits=color_range,
    colormap=IMPRINT_SEQ,
    label=SALES,
    labelsize=18,
    labelcolor=INK,
    ticklabelsize=16,
    ticklabelcolor=INK_SOFT,
    tickcolor=INK_SOFT,
    width=20,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit=2)
