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

# --- Theme tokens -----------------------------------------------------------
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for marks (colored lines on the page), per theme
const IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const DATE = "Date"                       # role: date
const SALES = "Daily sales (USD thousands)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
Random.seed!(42)
dates = Date(2021, 1, 1):Day(1):Date(2024, 12, 31)
n_days = length(dates)
day_index = collect(0:(n_days-1))
day_of_year = dayofyear.(dates)

trend = 1.0 .+ 0.05 .* (day_index ./ 365)
weekly_pattern = 0.10 .* sin.(2π .* day_index ./ 7)
holiday_peak = 0.65 .* exp.(-((day_of_year .- 350) .^ 2) ./ (2 * 16^2))
back_to_school = 0.20 .* exp.(-((day_of_year .- 240) .^ 2) ./ (2 * 20^2))
noise = 3.0 .* randn(n_days)
daily_sales = max.(40.0 .* trend .* (1.0 .+ holiday_peak .+ back_to_school .+ weekly_pattern) .+ noise, 5.0)

df = DataFrame(DATE => collect(dates), SALES => daily_sales)

# Plot: reads only df and the constants above
order = sortperm(df[!, DATE])
d = df[!, DATE][order]
sales = coalesce.(df[!, SALES][order], NaN)

# Spiral geometry (Archimedean): one revolution per calendar year, constant radial spacing
years = year.(d)
first_year = minimum(years)
n_cycles = length(unique(years))
turns = (years .- first_year) .+ (dayofyear.(d) .- 1) ./ daysinyear.(d)
r_inner = 0.35
r_growth_per_cycle = 0.62 / n_cycles
radius = r_inner .+ r_growth_per_cycle .* turns

phi = π / 2 .- 2π .* turns                    # rotate so each cycle starts at the top
x = radius .* cos.(phi)
y = radius .* sin.(phi)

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

# Radial grid lines at month boundaries, month names on the rim between them
r_outer = r_inner + r_growth_per_cycle * n_cycles + 0.05
r_label = r_outer + 0.09
month_start = [(dayofyear(Date(2023, m, 1)) - 1) / 365 for m in 1:12]
month_end = vcat(month_start[2:end], 1.0)
for m in 1:12
    ang = π / 2 - 2π * month_start[m]
    lines!(
        ax,
        [r_inner * cos(ang), r_outer * cos(ang)],
        [r_inner * sin(ang), r_outer * sin(ang)];
        color=(INK_SOFT, 0.25),
        linewidth=1,
    )
    mid = π / 2 - 2π * (month_start[m] + month_end[m]) / 2
    text!(
        ax,
        r_label * cos(mid),
        r_label * sin(mid);
        text=Dates.monthabbr(m),
        color=INK_SOFT,
        fontsize=15,
        align=(:center, :center),
    )
end

# Spiral line: color encodes daily sales over the full data range
color_range = extrema(filter(!isnan, sales))
lines!(
    ax, x, y;
    color=sales,
    colormap=IMPRINT_SEQ_MARKS,
    colorrange=color_range,
    linewidth=3.5,
)

# Label the start of each yearly cycle on the spiral
for cycle in 0:(n_cycles-1)
    text!(
        ax,
        0.0,
        r_inner + r_growth_per_cycle * cycle - 0.05;
        text=string(first_year + cycle),
        color=INK_SOFT,
        fontsize=14,
        align=(:center, :center),
    )
end

lim = r_label + 0.12
limits!(ax, -lim, lim, -lim, lim)

Colorbar(
    fig[1, 2],
    limits=color_range,
    colormap=IMPRINT_SEQ_MARKS,
    label=SALES,
    labelcolor=INK,
    ticklabelcolor=INK_SOFT,
    width=18,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit=2)
