# anyplot.ai
# windrose-basic: Wind Rose Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------------
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
GRID        = RGBAf(red(INK), green(INK), blue(INK), 0.15)

# Ordered speed bins take discrete steps of the Imprint sequential marks ramp.
ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# --- Geometry helpers -----------------------------------------------------------
# North at top, angles increasing clockwise (meteorological convention).
compass_to_screen(deg) = pi / 2 - deg2rad(deg)

function wedge_points(center_deg, half_width_deg, r0, r1; n = 24)
    a_hi = compass_to_screen(center_deg + half_width_deg)
    a_lo = compass_to_screen(center_deg - half_width_deg)
    outer = [Point2f(r1 * cos(a), r1 * sin(a)) for a in range(a_hi, a_lo, length = n)]
    inner = [Point2f(r0 * cos(a), r0 * sin(a)) for a in range(a_lo, a_hi, length = n)]
    return vcat(outer, inner)
end

# Columns: set these to your table's column names
const DIRECTION = "Wind Direction (deg)"  # role: direction
const SPEED = "Wind Speed"                # role: speed

# Data
# Simulated year of hourly wind observations at a coastal weather station:
# a prevailing southwesterly flow, a sheltered northeast-to-east side, and
# the strongest winds arriving mainly from the southwest.
Random.seed!(42)
n_obs = 8000

# Share of hours per compass sector (N, NE, E, SE, S, SW, W, NW), in percent
sector_share = [8.0, 3.0, 3.0, 8.0, 16.0, 27.0, 18.0, 17.0]
sector_count = round.(Int, sector_share ./ 100 .* n_obs)

# Share of hours per speed bin (0-5, 5-10, 10-15, 15+ m/s): southwest vs. the rest
bin_probs_sw = [0.30, 0.378, 0.238, 0.084]
bin_probs_rest = [0.45, 0.45, 0.09, 0.01]

directions = Float64[]
speeds = Float64[]
for (k, count) in enumerate(sector_count)
    center = (k - 1) * 45.0
    append!(directions, mod.(center .+ 45.0 .* (rand(count) .- 0.5), 360.0))
    probs = k == 6 ? bin_probs_sw : bin_probs_rest
    bin = [something(findfirst(>=(rand()), cumsum(probs)), 4) for _ in 1:count]
    lows = [0.1, 5.0, 10.0, 15.0]
    widths = [4.9, 5.0, 5.0, 0.0]
    append!(speeds, [lows[b] + (b < 4 ? widths[b] * rand() : 8.0 * rand()^2) for b in bin])
end

df = DataFrame(DIRECTION => directions, SPEED => speeds)

# Plot
# Bin the observations into 8 compass sectors x 4 speed bins, as % of all rows.
rows = dropmissing(df, [DIRECTION, SPEED])
n_rows = nrow(rows)

dir_labels = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
n_dirs = length(dir_labels)
sector_width = 360.0 / n_dirs
dir_bin = [Int(mod(round(d / sector_width), n_dirs)) + 1 for d in rows[!, DIRECTION]]

speed_edges = [5.0, 10.0, 15.0]
speed_labels = ["0-5 m/s", "5-10 m/s", "10-15 m/s", "15+ m/s"]
n_speed = length(speed_labels)
speed_colors = [get(ANYPLOT_SEQ_MARKS, (s - 1) / max(n_speed - 1, 1)) for s in 1:n_speed]
speed_bin = [something(findfirst(>(s), speed_edges), n_speed) for s in rows[!, SPEED]]

freq = zeros(Float64, n_dirs, n_speed)
for (d, s) in zip(dir_bin, speed_bin)
    freq[d, s] += 1.0
end
freq .= 100.0 .* freq ./ n_rows

title_str = "windrose-basic · julia · makie · anyplot.ai"

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = title_str,
    titlesize = 27,
    titlecolor = INK,
    titlegap = 14,
    subtitle = "Wind from each direction (% of hours)",
    subtitlesize = 21,
    subtitlecolor = INK_SOFT,
    subtitlegap = 10,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

r_max_data = maximum(sum(freq, dims = 2))
ring_step = 5.0
n_rings = ceil(Int, r_max_data / ring_step)
r_axis_max = n_rings * ring_step

# Radial grid rings (drawn first, beneath the data)
for k in 1:n_rings
    r = k * ring_step
    ring = [Point2f(r * cos(a), r * sin(a)) for a in range(0, 2pi, length = 200)]
    lines!(ax, ring, color = GRID, linewidth = 1.2)
end

# Direction spokes
for d in 0:(n_dirs - 1)
    a = compass_to_screen(d * sector_width)
    lines!(
        ax,
        [Point2f(0, 0), Point2f(r_axis_max * cos(a), r_axis_max * sin(a))],
        color = GRID, linewidth = 1.2,
    )
end

# Stacked wedges — one per direction sector, speed bins stacked outward
gap_deg = 4.0
half_width = sector_width / 2 - gap_deg / 2

for d in 1:n_dirs
    center = (d - 1) * sector_width
    r_cum = 0.0
    for s in 1:n_speed
        r0 = r_cum
        r1 = r_cum + freq[d, s]
        if freq[d, s] > 0
            poly!(
                ax, wedge_points(center, half_width, r0, r1),
                color = speed_colors[s],
                strokecolor = PAGE_BG, strokewidth = 1.5,
            )
        end
        r_cum = r1
    end
end

# Radial (frequency) tick labels along the shared boundary of whichever two
# adjacent sectors carry the least combined data, centered exactly on that
# boundary line so the text never drifts sideways into a wedge's fill.
sector_totals = vec(sum(freq, dims = 2))
gap_idx = argmin([sector_totals[d] + sector_totals[mod1(d + 1, n_dirs)] for d in 1:n_dirs])
gap_angle = compass_to_screen((gap_idx - 0.5) * sector_width)
for k in 1:n_rings
    r = k * ring_step
    text!(
        ax, r * cos(gap_angle), r * sin(gap_angle);
        text = "$(round(Int, r))%",
        fontsize = 17, color = INK_SOFT, align = (:center, :center),
    )
end

# Compass direction labels around the outer ring
for d in 0:(n_dirs - 1)
    a = compass_to_screen(d * sector_width)
    label_r = r_axis_max * 1.12
    text!(
        ax, label_r * cos(a), label_r * sin(a);
        text = dir_labels[d + 1], fontsize = 22, color = INK, align = (:center, :center),
    )
end

limits!(ax, -r_axis_max * 1.28, r_axis_max * 1.28, -r_axis_max * 1.28, r_axis_max * 1.28)

# Legend floats inside the axis itself (not a separate grid column) so the
# polar chart is centered on the full square canvas; it lands in the corner
# with the least wedge data, putting otherwise-empty space to use.
Legend(
    fig[1, 1],
    [PolyElement(color = speed_colors[s]) for s in 1:n_speed],
    speed_labels,
    SPEED;
    tellwidth = false, tellheight = false, halign = :right, valign = :top,
    margin = (0, 24, 0, 24),
    titlecolor = INK, labelcolor = INK_SOFT,
    titlesize = 21, labelsize = 18,
    backgroundcolor = ELEVATED_BG, framevisible = false,
    patchsize = (22, 22), rowgap = 8,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
