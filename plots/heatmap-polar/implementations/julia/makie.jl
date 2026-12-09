# anyplot.ai
# heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using ColorSchemes
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for colored cells that fill the plot (fields stops, per theme)
ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# The radial (day) tick labels sit on the low-value cells at the 12am spoke: pale mint on
# light, dark olive on dark, so the theme's own ink reads on them in both themes.

# Columns: set these to your table's column names
const HOUR   = "Hour of day"            # role: angular
const DAY    = "Day of week"            # role: radial
const VISITS = "Avg. Hourly Visits"     # role: value

# Data — hourly web-app traffic by hour of day (angular) and day of week (radial)
Random.seed!(42)

hours = 0:23
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Weekday: broad mid-morning/mid-afternoon work-hours bump + small evening check-in.
# Weekend: single, later and lower midday-to-evening bump. Circular hour distance keeps
# the pattern continuous across the 11pm/12am wrap.
weekday_pattern = [
    20 + 55 * exp(-(min(abs(h - 10), 24 - abs(h - 10)))^2 / 18) +
         45 * exp(-(min(abs(h - 15), 24 - abs(h - 15)))^2 / 18) +
         18 * exp(-(min(abs(h - 20), 24 - abs(h - 20)))^2 / 8)
    for h in hours
]
weekend_pattern = [
    15 + 60 * exp(-(min(abs(h - 13), 24 - abs(h - 13)))^2 / 32) +
         35 * exp(-(min(abs(h - 20), 24 - abs(h - 20)))^2 / 18)
    for h in hours
]
day_scale = [0.75, 0.90, 1.05, 1.20, 1.35, 0.55, 0.45]

visits = Array{Float64}(undef, length(hours), length(days))
for (d, scale) in enumerate(day_scale)
    pattern = d <= 5 ? weekday_pattern : weekend_pattern
    visits[:, d] = max.(0.0, scale .* pattern .+ 4 .* randn(length(hours)))
end

df = DataFrame(
    HOUR => repeat(collect(hours); outer = length(days)),
    DAY => repeat(days; inner = length(hours)),
    VISITS => vec(visits),
)

# Plot — reads only df and the constants above
hour_levels = sort(unique(df[!, HOUR]))
day_levels = unique(df[!, DAY])
n_hours = length(hour_levels)
n_days = length(day_levels)
vmin = minimum(skipmissing(df[!, VISITS]))
vmax = maximum(skipmissing(df[!, VISITS]))

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    title = "heatmap-polar · julia · makie · anyplot.ai",
    titlesize = 22,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    direction = -1,
    theta_0 = -pi / 2,
    thetaticks = (range(0, 2π, length = 5)[1:4], ["12am", "6am", "12pm", "6pm"]),
    rticks = (0.5:1:(n_days - 0.5), day_levels),
    rtickangle = π / 8,
    thetaticklabelsize = 15,
    rticklabelsize = 17,
    thetaticklabelcolor = INK_SOFT,
    rticklabelcolor = INK,
    rticklabelstrokewidth = 0.0,
    rgridcolor = (INK, 0.15),
    thetagridcolor = (INK, 0.15),
    spinecolor = INK_SOFT,
)

# One ring segment per cell: a band! wedge with the angles running along the arc
for row in eachrow(df)
    ismissing(row[VISITS]) && continue
    ring = findfirst(==(row[DAY]), day_levels)
    slot = findfirst(==(row[HOUR]), hour_levels)
    theta = range((slot - 1) * 2π / n_hours, slot * 2π / n_hours, length = 12)
    shade = get(ANYPLOT_SEQ_FIELDS, (row[VISITS] - vmin) / (vmax - vmin))
    band!(
        ax, theta, fill(ring - 1.0, length(theta)), fill(Float64(ring), length(theta));
        color = shade,
    )
end

# Thin cell borders drawn over the wedges: one spoke per hour edge, one ring per day edge
spoke_pts = Point2f[]
for slot in 0:(n_hours - 1)
    theta = slot * 2π / n_hours
    push!(spoke_pts, Point2f(theta, 0), Point2f(theta, n_days), Point2f(NaN, NaN))
end
lines!(ax, spoke_pts, color = (PAGE_BG, 0.4), linewidth = 1)

ring_pts = Point2f[]
arc_theta = range(0, 2π, length = 145)
for r in 0:n_days
    for theta in arc_theta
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
