# anyplot.ai
# gauge-basic: Basic Gauge Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-30

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette colors for zone semantics (low → high)
const ZONE_COLORS = [colorant"#AE3030", colorant"#DDCC77", colorant"#009E73"]  # poor, acceptable, good
const ZONE_NAMES  = ["Poor", "Acceptable", "Good"]

# Columns: set these to your table's column names
const VALUE       = "Current value"  # role: value
const MIN_VALUE   = "Minimum"        # role: min_value
const MAX_VALUE   = "Maximum"        # role: max_value
const THRESHOLDS  = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Constants
const METRIC_NAME = "Customer Satisfaction Score"

# Data: replace this block with your own table, for example df = CSV.read("gauge.csv", DataFrame)
df = DataFrame(
    VALUE       => [78.0],
    MIN_VALUE   => [0.0],
    MAX_VALUE   => [100.0],
    THRESHOLDS[1] => [40.0],
    THRESHOLDS[2] => [70.0],
)

# Plot: reads only df and the constants above
# coalesce turns a missing cell into NaN instead of an error
cell(col) = Float64(coalesce(df[1, col], NaN))
csat_score = cell(VALUE)
gauge_min  = cell(MIN_VALUE)
gauge_max  = cell(MAX_VALUE)
bounds     = [gauge_min, cell(THRESHOLDS[1]), cell(THRESHOLDS[2]), gauge_max]

# Angle mapping: value → arc angle (π at left/min, 0 at right/max)
to_angle(v) = π * (1.0 - (v - gauge_min) / (gauge_max - gauge_min))
θ_val = to_angle(csat_score)

# Arc geometry
r_in  = 0.58
r_out = 1.00
n_pts = 150

# Figure — square canvas
fig = Figure(
    size            = (1200, 1200),
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    aspect             = DataAspect(),
    backgroundcolor    = PAGE_BG,
    title              = "gauge-basic · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    titlegap           = 12,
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

# Draw the color zones as ring sectors between consecutive bounds
for i in 1:3
    all(isfinite, bounds[i:i + 1]) || continue  # a missing bound leaves its zone undrawn
    θ_zone = range(to_angle(bounds[i]), to_angle(bounds[i + 1]), n_pts)
    sector = vcat(
        [Point2f(r_out * cos(θ), r_out * sin(θ)) for θ in θ_zone],
        [Point2f(r_in  * cos(θ), r_in  * sin(θ)) for θ in reverse(θ_zone)],
    )
    poly!(ax, sector; color = ZONE_COLORS[i], strokewidth = 0)
end

# Scale ticks and value labels outside the arc
for tv in (isfinite(gauge_min + gauge_max) ? range(gauge_min, gauge_max; length = 6) : Float64[])
    θt = to_angle(tv)
    lines!(ax,
        [( r_out + 0.04) * cos(θt), (r_out + 0.11) * cos(θt)],
        [( r_out + 0.04) * sin(θt), (r_out + 0.11) * sin(θt)];
        color = INK_SOFT, linewidth = 2,
    )
    text!(ax,
        (r_out + 0.24) * cos(θt),
        (r_out + 0.24) * sin(θt);
        text = string(round(Int, tv)),
        fontsize = 18,
        align = (:center, :center),
        color = INK_SOFT,
    )
end

# Needle pointing to current value
r_needle = 0.86
lines!(ax,
    [0.0, r_needle * cos(θ_val)],
    [0.0, r_needle * sin(θ_val)];
    color = INK, linewidth = 5,
)

# Center pivot dot
scatter!(ax, [0.0], [0.0]; color = INK, markersize = 24, strokewidth = 0)

# Value label — prominent display below needle pivot
text!(ax, 0.0, -0.18;
    text = isfinite(csat_score) ? "$(round(Int, csat_score))%" : "",
    fontsize = 100,
    align = (:center, :center),
    color = INK,
)

# Metric name
text!(ax, 0.0, -0.52;
    text = METRIC_NAME,
    fontsize = 26,
    align = (:center, :center),
    color = INK_SOFT,
)

# Zone legend
fmt(v) = isfinite(v) ? string(round(Int, v)) : "?"
zone_labels = ["$(ZONE_NAMES[i]) ($(fmt(bounds[i]))–$(fmt(bounds[i + 1])))" for i in 1:3]
Legend(
    fig[2, 1],
    [PolyElement(color = c) for c in ZONE_COLORS],
    zone_labels;
    orientation      = :horizontal,
    framevisible     = false,
    labelcolor       = INK_SOFT,
    labelsize        = 20,
    patchsize        = (30, 18),
    padding          = (8, 8, 8, 8),
    backgroundcolor  = PAGE_BG,
    tellwidth        = false,
)

rowsize!(fig.layout, 2, Fixed(60))
limits!(ax, -1.52, 1.52, -0.70, 1.38)

save("plot-$(THEME).png", fig; px_per_unit = 2)
