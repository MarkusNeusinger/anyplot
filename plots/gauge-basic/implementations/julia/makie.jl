# anyplot.ai
# gauge-basic: Basic Gauge Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const NEUTRAL     = THEME == "light" ? colorant"#B8B7B0" : colorant"#4A4A44"  # track without thresholds

# Imprint palette anchors for zone semantics: good (green) → caution (amber) → bad (red)
const ZONE_RAMP   = [colorant"#009E73", colorant"#DDCC77", colorant"#AE3030"]

# Constants
const METRIC_NAME = "Water level of the river"
const UNIT        = "m"
const ZONE_NAMES  = ["Normal", "Flood warning", "Flood"]  # named only when the table has exactly these zones

# Columns: set these to your table's column names
const VALUE       = "Water level (m)"  # role: value
const MIN_VALUE   = "Minimum"          # role: min_value
const MAX_VALUE   = "Maximum"          # role: max_value
const THRESHOLDS  = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Data: replace this block with your own table, for example df = CSV.read("gauge.csv", DataFrame)
# An invented reading: flood limits are set per gauge station, so these two limits belong to this one
df = DataFrame(
    VALUE         => [2.6],
    MIN_VALUE     => [0.0],
    MAX_VALUE     => [8.0],
    THRESHOLDS[1] => [5.0],
    THRESHOLDS[2] => [6.5],
)

# Plot: reads only df and the constants above
# coalesce turns a missing cell into NaN instead of an error
cell(col) = Float64(coalesce(df[1, col], NaN))
level      = cell(VALUE)
gauge_min  = cell(MIN_VALUE)
gauge_max  = cell(MAX_VALUE)
limits     = filter(isfinite, [cell(c) for c in THRESHOLDS if c in names(df)])
bounds     = [gauge_min; limits; gauge_max]
n_zones    = length(bounds) - 1

# A number keeps the decimals it has in the table: 5.0 reads "5", 6.5 reads "6.5"
function fmt(v)
    isfinite(v) || return "?"
    s = string(round(v; digits = 6))
    return endswith(s, ".0") ? s[1:(end - 2)] : s
end

# Angle mapping: value → arc angle (π at left/min, 0 at right/max); a value beyond an end stops there
to_angle(v) = π * (1.0 - (clamp(v, gauge_min, gauge_max) - gauge_min) / (gauge_max - gauge_min))
θ_val = to_angle(level)

# Zone colours: steps from green to red through amber; no limits at all gives one neutral track
function zone_color(i, n)
    n == 1 && return NEUTRAL
    t = (i - 1) / (n - 1) * (length(ZONE_RAMP) - 1)
    k = min(floor(Int, t) + 1, length(ZONE_RAMP) - 1)
    return weighted_color_mean(t - (k - 1), ZONE_RAMP[k + 1], ZONE_RAMP[k])
end
zone_colors = [zone_color(i, n_zones) for i in 1:n_zones]

# Key entries: the zone's range, with its name when the table has the three named zones
zone_labels = [
    (n_zones == length(ZONE_NAMES) ? "$(ZONE_NAMES[i]) (" : "(") *
    "$(fmt(bounds[i]))–$(fmt(bounds[i + 1])) $UNIT)"
    for i in 1:n_zones
]

# Arc geometry
r_in  = 0.60
r_out = 1.00
n_pts = 150

# Figure — landscape canvas
fig = Figure(
    size            = (1600, 900),
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    aspect             = DataAspect(),
    backgroundcolor    = PAGE_BG,
    title              = "gauge-basic · julia · makie · anyplot.ai",
    titlesize          = 26,
    titlecolor         = INK,
    titlegap           = 4,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

# Draw the colour zones as ring sectors between consecutive bounds
for i in 1:n_zones
    all(isfinite, bounds[i:i + 1]) || continue  # a missing bound leaves its zone undrawn
    θ_zone = range(to_angle(bounds[i]), to_angle(bounds[i + 1]), n_pts)
    sector = vcat(
        [Point2f(r_out * cos(θ), r_out * sin(θ)) for θ in θ_zone],
        [Point2f(r_in  * cos(θ), r_in  * sin(θ)) for θ in reverse(θ_zone)],
    )
    poly!(ax, sector; color = zone_colors[i], strokewidth = 0)
end

# Each limit and both ends numbered at its boundary, outside the arc
for bv in bounds
    isfinite(bv) || continue
    θt = to_angle(bv)
    lines!(ax,
        [(r_out + 0.02) * cos(θt), (r_out + 0.07) * cos(θt)],
        [(r_out + 0.02) * sin(θt), (r_out + 0.07) * sin(θt)];
        color = INK_SOFT, linewidth = 2.5,
    )
    text!(ax,
        (r_out + 0.14) * cos(θt),
        (r_out + 0.14) * sin(θt);
        text = fmt(bv),
        fontsize = 26,
        align = (:center, :center),
        color = INK_SOFT,
    )
end

# Needle: ends just short of the band
if isfinite(level)
    r_needle = r_in - 0.04
    lines!(ax,
        [0.0, r_needle * cos(θ_val)],
        [0.0, r_needle * sin(θ_val)];
        color = INK, linewidth = 6,
    )
end

# Centre pivot
scatter!(ax, [0.0], [0.0]; color = INK, markersize = 26, strokewidth = 0)

# Value label below the pivot, the measure's name below it
text!(ax, 0.0, -0.19;
    text = isfinite(level) ? "$(fmt(level)) $UNIT" : "",
    fontsize = 80,
    align = (:center, :center),
    color = INK,
)
text!(ax, 0.0, -0.41;
    text = METRIC_NAME,
    fontsize = 32,
    align = (:center, :center),
    color = INK_SOFT,
)

# Zone key
Legend(
    fig[2, 1],
    [PolyElement(color = c) for c in zone_colors],
    zone_labels;
    orientation      = :horizontal,
    framevisible     = false,
    labelcolor       = INK_SOFT,
    labelsize        = 24,
    patchsize        = (36, 22),
    padding          = (4, 4, 4, 4),
    backgroundcolor  = PAGE_BG,
    tellwidth        = false,
)

rowsize!(fig.layout, 2, Fixed(50))
rowgap!(fig.layout, 0)
colsize!(fig.layout, 1, Relative(1))
limits!(ax, -1.33, 1.33, -0.47, 1.16)

save("plot-$(THEME).png", fig; px_per_unit = 2)
