# anyplot.ai
# polar-bar: Polar Bar Chart (Wind Rose)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint sequential ramp (marks stops): ordered categories take steps of it
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const DIRECTION = "Wind direction"      # role: direction
const SPEED_BAND = "Wind speed"         # role: extra
const HOURS = "Observed hours per year" # role: frequency

# Data: replace this block with your own table, for example df = CSV.read("wind.csv", DataFrame)
# Meteorological station: hours per year a wind was observed, split by compass
# direction and speed band. The prevailing wind blows from the SW-W quadrant,
# a common mid-latitude pattern.
Random.seed!(42)
directions = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
bearings_deg = collect(0:45:315)
speed_bins = ["Light (0-10 kn)", "Moderate (10-20 kn)", "Strong (20-30 kn)"]

prevailing_bearing = 247.5
base_hours = 60.0 .+ 40.0 .* cosd.(bearings_deg .- prevailing_bearing)
total_hours = round.(Int, base_hours .+ rand(length(directions)) .* 15.0)

light_hours = round.(Int, total_hours .* (0.55 .+ 0.05 .* rand(length(directions))))
moderate_hours = round.(Int, total_hours .* (0.30 .+ 0.05 .* rand(length(directions))))
strong_hours = max.(total_hours .- light_hours .- moderate_hours, 3)

df = DataFrame(
    DIRECTION => repeat(directions, length(speed_bins)),
    SPEED_BAND => repeat(speed_bins; inner = length(directions)),
    HOURS => vcat(light_hours, moderate_hours, strong_hours),
)

# Plot: reads only df and the constants above
categories = unique(df[!, DIRECTION])
bands = unique(df[!, SPEED_BAND])
n_categories = length(categories)
sector_rad = 2pi / n_categories
bearings_rad = [(i - 1) * sector_rad for i in 1:n_categories]
bar_half_width = sector_rad * 0.30  # < sector/2 so adjacent wedges stay visibly separated

hours_by_band = [
    sum(skipmissing(df[(df[!, DIRECTION] .== c) .& (df[!, SPEED_BAND] .== s), HOURS])) for c in categories, s in bands
]
# speed bands are ordered: Light -> Strong runs through the ramp from low to high
band_colors = [ANYPLOT_SEQ_MARKS[(b - 1) / max(length(bands) - 1, 1)] for b in eachindex(bands)]
row_totals = vec(sum(hours_by_band, dims = 2))
r_grid_max = maximum(row_totals)
# round tick step (1, 2, 2.5, 5 x 10^k) giving about five rings
tick_mag = 10.0^floor(log10(r_grid_max / 5))
tick_step = tick_mag * first(m for m in (1, 2, 2.5, 5, 10) if m * tick_mag >= r_grid_max / 5)
r_ticks = collect(tick_step:tick_step:r_grid_max)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

# theta_0 = -pi/2, direction = -1 puts N at 12 o'clock and advances clockwise
ax = PolarAxis(
    fig[1, 1];
    theta_0 = -pi / 2,
    direction = -1,
    title = "polar-bar · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    thetaticks = (bearings_rad, categories),
    thetaticklabelsize = 16,
    thetaticklabelcolor = INK,
    thetagridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    rticks = r_ticks,
    # the innermost ring keeps its gridline but not its label: every gap
    # between bars is narrower than the text at that radius
    rtickformat = vs -> [v == first(r_ticks) ? "" : "$(round(Int, v)) h" for v in vs],
    rtickangle = bearings_rad[1] + sector_rad * 0.5,  # in the N-NE gap, clear of both bars
    rticklabelsize = 13,
    rticklabelcolor = INK_SOFT,
    rgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    spinecolor = INK_SOFT,
    rlimits = (0, r_grid_max * 1.12),
)

# `band!` respects PolarAxis's per-vertex transform, so sampling each band
# across an arc gives it a true curved outer edge.
n_arc = 24
for i in 1:n_categories
    ts = collect(range(bearings_rad[i] - bar_half_width, bearings_rad[i] + bar_half_width, length = n_arc))
    r0 = 0.0
    for b in eachindex(bands)
        r1 = r0 + hours_by_band[i, b]
        band!(ax, ts, fill(r0, n_arc), fill(r1, n_arc); color = band_colors[b])
        if b < length(bands)
            lines!(ax, ts, fill(r1, n_arc); color = PAGE_BG, linewidth = 1.5)
        end
        r0 = r1
    end
end

# Legend below the polar axis
Legend(
    fig[2, 1],
    [PolyElement(color = band_colors[b]) for b in eachindex(bands)],
    bands,
    SPEED_BAND;
    orientation = :horizontal,
    tellwidth = false,
    halign = :center,
    margin = (10, 10, 10, 10),
    labelsize = 16,
    labelcolor = INK_SOFT,
    titlesize = 16,
    titlecolor = INK,
    framecolor = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
