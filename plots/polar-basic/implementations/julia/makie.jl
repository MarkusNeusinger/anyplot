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
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Columns ------------------------------------------------------------------
const HOUR = "Hour of day"                  # role: theta
const CONSUMPTION = "Consumption (kWh)"     # role: radius

# Data
# Hourly household energy consumption (kWh) — a bimodal morning/evening pattern
Random.seed!(42)
hours = collect(0:23)
morning_peak = 1.2 .* exp.(-0.5 .* ((hours .- 7) ./ 1.5) .^ 2)
evening_peak = 2.0 .* exp.(-0.5 .* ((hours .- 19) ./ 2.0) .^ 2)
noise = 0.12 .* randn(length(hours))
df = DataFrame(HOUR => hours, CONSUMPTION => 0.8 .+ morning_peak .+ evening_peak .+ noise)

# Plot
period = maximum(skipmissing(df[!, HOUR])) + 1                       # the cycle length, in hours
theta = df[!, HOUR] ./ period .* 2pi
radius = coalesce.(df[!, CONSUMPTION], NaN)
theta_closed = vcat(theta, 2pi)                          # wrap the last segment back to the start
radius_closed = vcat(radius, radius[1])
tick_hours = round.(Int, (0:7) ./ 8 .* period)

fig = Figure(size = (1200, 1200), backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    theta_0 = -pi / 2,                         # start of the cycle at the top
    direction = -1,                            # hours advance clockwise, like a clock face
    title = "polar-basic · julia · makie · anyplot.ai",
    titlesize = 24,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    thetaticks = ((0:7) .* (pi / 4), [string(lpad(h, 2, '0'), ":00") for h in tick_hours]),
    thetaticklabelsize = 16,
    thetaticklabelcolor = INK_SOFT,
    rtickformat = values -> ["$(v) kWh" for v in values],
    rtickangle = pi * 0.7,                       # offset from the first spoke to avoid label clash
    rticklabelsize = 14,
    rticklabelcolor = INK_SOFT,
    spinecolor = INK_SOFT,
    rgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    thetagridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

lines!(ax, theta_closed, radius_closed; color = IMPRINT_PALETTE[1], linewidth = 3)
scatter!(
    ax, theta, radius;
    color = IMPRINT_PALETTE[1], markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
