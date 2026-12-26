# anyplot.ai
# polar-basic: Basic Polar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]  # Imprint palette position 1 — always first series

# --- Columns: set these to your table's column names ----------------------------
const HOUR = "Hour of day"                   # role: theta
const NOISE = "Noise level (dB(A))"          # role: radius

# Data: replace this block with your own table, for example df = CSV.read("noise.csv", DataFrame)
# Hourly noise level at an invented city street: quiet at 03:00, rush hours at 08:00 and 17:00
df = DataFrame(
    HOUR => collect(0:23),
    NOISE => [46, 44, 43, 42, 44, 49, 57, 63, 67, 65, 62, 61,
              62, 61, 60, 62, 65, 68, 66, 62, 58, 54, 50, 47],
)

# Plot: reads only df and the constants above
period = round(Int, maximum(skipmissing(df[!, HOUR]))) + 1  # hours in one cycle
theta = coalesce.(df[!, HOUR], NaN) ./ period .* 2pi
radius = coalesce.(df[!, NOISE], NaN)
theta_closed = vcat(theta, 2pi)              # wrap the last segment back to hour 0
radius_closed = vcat(radius, radius[1])
tick_hours = 0:max(period ÷ 8, 1):(period - 1)   # a label every eighth of the cycle
r_floor = 30                                 # center: decibels have no meaningful zero
r_ceiling = ceil(Int, maximum(skipmissing(df[!, NOISE])) / 10) * 10  # outermost ring, above the loudest hour

fig = Figure(size = (1200, 1200), backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    theta_0 = -pi / 2,                         # midnight at the top
    direction = -1,                            # hours advance clockwise, like a clock face
    title = "Hourly Street Noise in dB(A) · polar-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlefont = :bold,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    thetaticks = (
        tick_hours ./ period .* 2pi,
        [string(lpad(h, 2, '0'), ":00") for h in tick_hours],
    ),
    thetaticklabelsize = 14,
    thetaticklabelcolor = INK_SOFT,
    rlimits = (r_floor, r_ceiling),
    radius_at_origin = r_floor,                     # the floor value sits exactly at the center
    sample_density = 360,                     # smooth round rings and rim
    rticks = r_floor:10:r_ceiling,
    rtickformat = values -> [string(round(Int, v)) for v in values],
    rtickangle = pi / 8,                       # spoke beside the quiet night hours
    rticklabelsize = 14,
    rticklabelcolor = INK_SOFT,
    spinecolor = INK_SOFT,
    rgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    thetagridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

lines!(ax, theta_closed, radius_closed; color = BRAND, linewidth = 3)
scatter!(
    ax, theta, radius;
    color = BRAND, markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
