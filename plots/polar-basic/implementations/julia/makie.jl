# anyplot.ai
# polar-basic: Basic Polar Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Updated: 2026-07-25

using CairoMakie
using Colors
using DataFrames
using Random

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

# Columns: set these to your table's column names
const HOUR = "Hour of day"                 # role: theta
const CONSUMPTION = "Consumption (kWh)"    # role: radius

# Data: hourly household energy consumption (kWh), a bimodal morning/evening pattern
Random.seed!(42)
hour = 0:23
morning_peak = 1.2 .* exp.(-0.5 .* ((hour .- 7) ./ 1.5) .^ 2)
evening_peak = 2.0 .* exp.(-0.5 .* ((hour .- 19) ./ 2.0) .^ 2)
noise = 0.12 .* randn(length(hour))
df = DataFrame(HOUR => collect(hour), CONSUMPTION => 0.8 .+ morning_peak .+ evening_peak .+ noise)

# Plot: reads only df and the constants above
period = maximum(df[!, HOUR]) + 1
theta = df[!, HOUR] ./ period .* 2pi
radius = coalesce.(df[!, CONSUMPTION], NaN)
theta_closed = vcat(theta, 2pi)              # wrap the last segment back to hour 0
radius_closed = vcat(radius, radius[1])
radius_max = maximum(filter(!isnan, radius))
r_step = 10.0^floor(log10(radius_max))      # one decade-sized ring step, scales with the data
tick_hours = df[!, HOUR][1:3:end]            # one label every 3 hours
tick_labels = [string(lpad(h, 2, '0'), ":00") for h in tick_hours]

fig = Figure(size = (1200, 1200), backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    theta_0 = -pi / 2,                         # midnight at the top
    direction = -1,                            # hours advance clockwise, like a clock face
    title = "polar-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlefont = :bold,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    thetaticks = (tick_hours ./ period .* 2pi, tick_labels),
    thetaticklabelsize = 14,
    thetaticklabelcolor = INK_SOFT,
    rticks = 0:r_step:radius_max,
    rtickformat = values -> ["$(v) kWh" for v in values],
    rtickangle = pi / 8,                       # offset from the 00:00 spoke to avoid label clash
    rticklabelsize = 12,
    rticklabelcolor = INK_SOFT,
    spinecolor = INK_SOFT,
    rgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    thetagridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

band!(ax, theta_closed, zeros(length(theta_closed)), radius_closed; color = (BRAND, 0.15))
lines!(ax, theta_closed, radius_closed; color = BRAND, linewidth = 3)
scatter!(
    ax, theta, radius;
    color = BRAND, markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
