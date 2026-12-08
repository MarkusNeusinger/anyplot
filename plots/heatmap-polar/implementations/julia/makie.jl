# anyplot.ai
# heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# The radial (day) tick labels sit on the heatmap cells, not on the page, so their
# ink and halo are fixed rather than theme-flipped: legible on light and dark cells.
LABEL_ON_DATA      = colorant"#1A1A17"
LABEL_ON_DATA_HALO = colorant"#FFFDF6"

# Imprint sequential ramp for fields (colored cells fill the plot), per theme
imprint_seq = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
HOUR = "Hour of day"            # role: angular
DAY = "Day of week"             # role: radial
VISITS = "Avg. Hourly Visits"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("traffic.csv", DataFrame)
Random.seed!(42)
day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
day_scale = [0.75, 0.90, 1.05, 1.20, 1.35, 0.55, 0.45]
cyc(h, c) = min(abs(h - c), 24 - abs(h - c))  # circular hour distance across the 11pm/12am wrap
weekday_pattern(h) = 20 + 55 * exp(-cyc(h, 10)^2 / 18) + 45 * exp(-cyc(h, 15)^2 / 18) + 18 * exp(-cyc(h, 20)^2 / 8)
weekend_pattern(h) = 15 + 60 * exp(-cyc(h, 13)^2 / 32) + 35 * exp(-cyc(h, 20)^2 / 18)
cells = [
    (h, day_names[d], max(0.0, day_scale[d] * (d <= 5 ? weekday_pattern(h) : weekend_pattern(h)) + 4 * randn()))
    for d in eachindex(day_names) for h in 0:23
]
df = DataFrame(HOUR => first.(cells), DAY => getindex.(cells, 2), VISITS => last.(cells))

# Plot: reads only df and the constants above
hours = sort(unique(skipmissing(df[!, HOUR])))
days = collect(skipmissing(unique(df[!, DAY])))
n_hours = length(hours)
theta_edges = range(0, 2π, length = n_hours + 1)
lo, hi = extrema(skipmissing(df[!, VISITS]))

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

hour_ticks = findall(h -> h % 6 == 0, hours)
hour_label(h) = h % 24 == 0 ? "12am" : h % 24 < 12 ? "$(h % 24)am" : h % 24 == 12 ? "12pm" : "$(h % 24 - 12)pm"

ax = PolarAxis(
    fig[1, 1];
    title = "heatmap-polar · julia · makie · anyplot.ai",
    titlesize = 22,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    direction = -1,
    theta_0 = -pi / 2,
    thetaticks = (theta_edges[hour_ticks], hour_label.(hours[hour_ticks])),
    rticks = (collect(eachindex(days)) .- 0.5, days),
    rtickangle = π / 4,
    thetaticklabelsize = 15,
    rticklabelsize = 15,
    thetaticklabelcolor = INK_SOFT,
    rticklabelcolor = LABEL_ON_DATA,
    rticklabelstrokewidth = 1.5,
    rticklabelstrokecolor = LABEL_ON_DATA_HALO,
    rgridcolor = (INK, 0.15),
    thetagridcolor = (INK, 0.15),
    spinecolor = INK_SOFT,
)

# heatmap! blanks a PolarAxis in CairoMakie, so every cell is a band! wedge whose
# color is looked up on the ramp from its value.
cell_color(v) = imprint_seq[(v - lo) / (hi - lo)]
for r in eachrow(dropmissing(df, [HOUR, DAY, VISITS]))
    i = findfirst(==(r[DAY]), days)
    j = findfirst(==(r[HOUR]), hours)
    arc = range(theta_edges[j], theta_edges[j + 1], length = 8)
    band!(ax, arc, fill(i - 1.0, length(arc)), fill(Float64(i), length(arc)); color = cell_color(r[VISITS]))
end

# Thin cell borders over the wedges: one spoke per hour edge, one ring per day edge.
spoke_pts = Point2f[]
for theta in theta_edges[1:end-1]
    push!(spoke_pts, Point2f(theta, 0), Point2f(theta, length(days)), Point2f(NaN, NaN))
end
lines!(ax, spoke_pts, color = (PAGE_BG, 0.7), linewidth = 1.2)

ring_pts = Point2f[]
arc_theta = range(0, 2π, length = 145)
for r in 0:length(days)
    for theta in arc_theta
        push!(ring_pts, Point2f(theta, r))
    end
    push!(ring_pts, Point2f(NaN, NaN))
end
lines!(ax, ring_pts, color = (PAGE_BG, 0.7), linewidth = 1.2)

Colorbar(
    fig[1, 2];
    colormap = imprint_seq,
    limits = (lo, hi),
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
