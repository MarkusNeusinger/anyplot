# anyplot.ai
# windbarb-basic: Wind Barb Plot for Meteorological Data
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1 — single series

# Constants
const CALM_KNOTS = 2.5  # below this speed a station is drawn as an open circle

# Columns: set these to your table's column names
const EAST  = "Distance east of the grid's south-west corner (km)"   # role: x
const NORTH = "Distance north of the grid's south-west corner (km)"  # role: y
const WIND_U = "Zonal wind u (knots)"                  # role: u
const WIND_V = "Meridional wind v (knots)"             # role: v

# Data: replace this block with your own table, for example df = CSV.read("winds.csv", DataFrame)
Random.seed!(42)
station_x = Float64[]
station_y = Float64[]
for grid_x in range(0.0, 10.0; length = 8), grid_y in range(0.0, 6.0; length = 6)
    push!(station_x, grid_x + 0.12 * randn())
    push!(station_y, grid_y + 0.10 * randn())
end

# Rankine vortex: solid-body rotation inside the radius, decay outside
center_x, center_y = 5.0, 3.0
radius_max, speed_max = 1.6, 52.0  # km / knots
wind_u = Float64[]
wind_v = Float64[]
for i in eachindex(station_x)
    dx = station_x[i] - center_x
    dy = station_y[i] - center_y
    r  = hypot(dx, dy) + 1e-6
    speed = r <= radius_max ? speed_max * (r / radius_max) : speed_max * (radius_max / r)
    speed = max(speed + 1.5 * randn(), 0.0)
    push!(wind_u, speed * -dy / r)  # cyclonic (counterclockwise) circulation
    push!(wind_v, speed * dx / r)
end

# The station nearest the eye is calm, the one nearest the peak-wind ring is a gale.
station_radius = hypot.(station_x .- center_x, station_y .- center_y)
eye_index = argmin(station_radius)
wind_u[eye_index], wind_v[eye_index] = 0.6, -0.4
gale_index = argmin(abs.(station_radius .- radius_max))
gale_scale = 55.0 / hypot(wind_u[gale_index], wind_v[gale_index])
wind_u[gale_index] *= gale_scale
wind_v[gale_index] *= gale_scale

df = DataFrame(EAST => station_x, NORTH => station_y, WIND_U => wind_u, WIND_V => wind_v)

# Plot: reads only df and the constants above
obs = dropmissing(df, [EAST, NORTH, WIND_U, WIND_V])
xs, ys = obs[!, EAST], obs[!, NORTH]
us, vs = obs[!, WIND_U], obs[!, WIND_V]

# Barb geometry in data units, scaled to the extent of the stations
span         = max(maximum(xs) - minimum(xs), maximum(ys) - minimum(ys), 1.0)
staff_len    = 0.055 * span
full_len     = staff_len * 0.5
half_len     = full_len * 0.5
tick_spacing = staff_len * 0.2
barb_offset  = -π / 3  # feathers lean outward, away from the station: 120° from the staff measured back toward it, on the same side as before

staff_points   = Point2f[]
barb_points    = Point2f[]
pennant_polys  = Vector{Point2f}[]
calm_x         = Float64[]
calm_y         = Float64[]

for i in eachindex(xs)
    speed = hypot(us[i], vs[i])
    x0, y0 = xs[i], ys[i]

    if speed < CALM_KNOTS
        push!(calm_x, x0)
        push!(calm_y, y0)
        continue
    end

    heading = atan(-vs[i], -us[i])  # the staff points FROM where the wind blows
    tip_x = x0 + staff_len * cos(heading)
    tip_y = y0 + staff_len * sin(heading)
    push!(staff_points, Point2f(x0, y0), Point2f(tip_x, tip_y))

    rounded_knots = round(Int, speed / 5) * 5
    n_pennants = rounded_knots ÷ 50
    n_full     = (rounded_knots % 50) ÷ 10
    n_half     = (rounded_knots % 10) >= 5 ? 1 : 0

    step = 0.0  # distance from the tip in units of tick_spacing
    for _ in 1:n_pennants
        base_x = tip_x - step * tick_spacing * cos(heading)
        base_y = tip_y - step * tick_spacing * sin(heading)
        far_x  = tip_x - (step + 1.2) * tick_spacing * cos(heading)
        far_y  = tip_y - (step + 1.2) * tick_spacing * sin(heading)
        apex_x = base_x + full_len * cos(heading + barb_offset)
        apex_y = base_y + full_len * sin(heading + barb_offset)
        push!(pennant_polys, [Point2f(base_x, base_y), Point2f(far_x, far_y), Point2f(apex_x, apex_y)])
        step += 2.2  # leave a gap so the next feather clears the triangle
    end
    for _ in 1:n_full
        base_x = tip_x - step * tick_spacing * cos(heading)
        base_y = tip_y - step * tick_spacing * sin(heading)
        push!(barb_points, Point2f(base_x, base_y),
              Point2f(base_x + full_len * cos(heading + barb_offset), base_y + full_len * sin(heading + barb_offset)))
        step += 1.0
    end
    for _ in 1:n_half
        base_x = tip_x - step * tick_spacing * cos(heading)
        base_y = tip_y - step * tick_spacing * sin(heading)
        push!(barb_points, Point2f(base_x, base_y),
              Point2f(base_x + half_len * cos(heading + barb_offset), base_y + half_len * sin(heading + barb_offset)))
        step += 1.0
    end
end

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = "windbarb-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = EAST,
    ylabel             = NORTH,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    aspect             = DataAspect(),  # equal scales keep every barb angle true
)

linesegments!(ax, staff_points; color = BRAND, linewidth = 2.2)
linesegments!(ax, barb_points; color = BRAND, linewidth = 2.2)
if !isempty(pennant_polys)
    poly!(ax, pennant_polys; color = BRAND, strokewidth = 0)
end
if !isempty(calm_x)
    scatter!(ax, calm_x, calm_y; marker = :circle, markersize = 18,
             color = :transparent, strokecolor = BRAND, strokewidth = 2.2)
end

save("plot-$(THEME).png", fig; px_per_unit = 2)
