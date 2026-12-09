# anyplot.ai
# heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot), per theme
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const HOUR   = "Hour of day"          # role: angular
const DAY    = "Day of week"          # role: radial
const VISITS = "Avg. Hourly Visits"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("traffic.csv", DataFrame)
Random.seed!(42)
day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
day_scale = [0.75, 0.90, 1.05, 1.20, 1.35, 0.55, 0.45]
# Circular hour distance keeps the pattern continuous across the 11pm/12am wrap
circ(h, c) = min(abs(h - c), 24 - abs(h - c))
weekday_pattern(h) = 20 + 55 * exp(-circ(h, 10)^2 / 18) + 45 * exp(-circ(h, 15)^2 / 18) + 18 * exp(-circ(h, 20)^2 / 8)
weekend_pattern(h) = 15 + 60 * exp(-circ(h, 13)^2 / 32) + 35 * exp(-circ(h, 20)^2 / 18)
hour_col = repeat(0:23, 7)
day_col = repeat(day_names; inner = 24)
visits_col = [
    max(0.0, day_scale[d] * (d <= 5 ? weekday_pattern(h) : weekend_pattern(h)) + 4 * randn())
    for d in 1:7 for h in 0:23
]
df = DataFrame(HOUR => hour_col, DAY => day_col, VISITS => visits_col)

# Plot: reads only df and the constants above
hours = sort(unique(df[!, HOUR]))
days = unique(df[!, DAY])
n_h, n_d = length(hours), length(days)
dtheta = 2π / n_h
values = collect(skipmissing(df[!, VISITS]))
vmin, vmax = minimum(values), maximum(values)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

tick_hours = hours[1:max(1, n_h ÷ 4):end]
tick_labels = [string(mod1(h, 12), fld(h, 12) % 2 == 0 ? "am" : "pm") for h in tick_hours]

ax = PolarAxis(
    fig[1, 1];
    title = "heatmap-polar · julia · makie · anyplot.ai",
    titlesize = 22,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    direction = -1,
    theta_0 = -pi / 2,
    thetaticks = ([(findfirst(==(h), hours) - 1) * dtheta for h in tick_hours], tick_labels),
    rticks = (0.5:1:(n_d - 0.5), days),
    rtickangle = π / 8,
    thetaticklabelsize = 15,
    rticklabelsize = 17,
    thetaticklabelcolor = INK_SOFT,
    rticklabelcolor = INK,
    rgridcolor = (INK, 0.15),
    thetagridcolor = (INK, 0.15),
    spinecolor = INK_SOFT,
)

# One band! wedge per cell: angles along the arc, inner and outer radius of its ring
for row in eachrow(df)
    ismissing(row[VISITS]) && continue
    i = findfirst(==(row[HOUR]), hours)
    j = findfirst(==(row[DAY]), days)
    thetas = range((i - 1) * dtheta, i * dtheta, length = 12)
    color = ANYPLOT_SEQ_FIELDS[(row[VISITS] - vmin) / (vmax - vmin)]
    band!(ax, thetas, fill(j - 1, length(thetas)), fill(j, length(thetas)); color = color)
end

# Thin cell borders in the page color, drawn above the cells: one spoke per hour
# edge, one ring per day edge
spoke_pts = Point2f[]
for i in 0:(n_h - 1)
    push!(spoke_pts, Point2f(i * dtheta, 0), Point2f(i * dtheta, n_d), Point2f(NaN, NaN))
end
lines!(ax, spoke_pts, color = (PAGE_BG, 0.4), linewidth = 1)

ring_pts = Point2f[]
for r in 0:n_d
    for theta in range(0, 2π, length = 145)
        push!(ring_pts, Point2f(theta, r))
    end
    push!(ring_pts, Point2f(NaN, NaN))
end
lines!(ax, ring_pts, color = (PAGE_BG, 0.4), linewidth = 1)

Colorbar(
    fig[1, 2];
    colormap = ANYPLOT_SEQ_FIELDS,
    limits = (vmin, vmax),
    label = VISITS,
    labelsize = 17,
    ticklabelsize = 13,
    labelcolor = INK,
    ticklabelcolor = INK_SOFT,
    width = 20,
)
colgap!(fig.layout, 15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
