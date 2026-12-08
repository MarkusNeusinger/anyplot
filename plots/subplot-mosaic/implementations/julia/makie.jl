# anyplot.ai
# subplot-mosaic: Mosaic Subplot Layout with Varying Sizes
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics: mean

# --- Theme tokens ------------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID_RGBA = RGBAf(INK.r, INK.g, INK.b, 0.15)
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const HOUR     = "Hour of day"            # role: x
const POWER    = "Power (kW)"             # role: y
const TEMP     = "Outdoor temp (°C)"      # role: z
const HUMIDITY = "Humidity (%)"           # role: z
const COST     = "Cumulative cost (USD)"  # role: y
const DEVICE   = "Device"                 # role: x
const DEVICE_KW = "Device draw (kW)"      # role: y

# Data: replace this block with your own table, for example df = CSV.read("energy.csv", DataFrame)
# Household energy dashboard, one day at 10-minute resolution.
Random.seed!(42)
n_steps = 144
time_hours = collect(range(0, 24; length = n_steps))

outdoor_temp = 18 .+ 8 .* sin.(2π .* (time_hours .- 9) ./ 24) .+ randn(n_steps) .* 0.6
heating_load = 0.06 .* max.(outdoor_temp .- 19, 0.0) .^ 1.5
evening_bump = 0.5 .* (sin.(2π .* (time_hours .- 18) ./ 24) .+ 1) .^ 2
power_draw = max.(0.9 .+ heating_load .+ evening_bump .+ 0.08 .* randn(n_steps), 0.3)
humidity = 55 .+ 10 .* sin.(2π .* (time_hours .- 3) ./ 24) .+ randn(n_steps) .* 3
electricity_rate = 0.18  # $/kWh

device_names = ["HVAC", "Water Heater", "Appliances", "Lighting", "Electronics"]
device_share = [0.46, 0.20, 0.16, 0.07, 0.11]  # shares of the day's mean draw, sum to 1
device_draw = device_share .* mean(power_draw)
pad(v, T) = vcat(convert(Vector{Union{Missing, T}}, v), fill(missing, n_steps - length(v)))
df = DataFrame(
    HOUR => time_hours,
    POWER => power_draw,
    TEMP => outdoor_temp,
    HUMIDITY => humidity,
    COST => cumsum(power_draw .* (10 / 60) .* electricity_rate),
    DEVICE => pad(device_names, String),
    DEVICE_KW => pad(device_draw, Float64),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [HOUR, POWER])
devices = dropmissing(df, [DEVICE, DEVICE_KW])
period_labels = ["Night", "Morning", "Afternoon", "Evening"]
period_edges = range(minimum(rows[!, HOUR]), maximum(rows[!, HOUR]); length = length(period_labels) + 1)
period_avg_draw = [
    mean(rows[(rows[!, HOUR] .>= lo) .& ((rows[!, HOUR] .< hi) .| (hi == last(period_edges))), POWER])
    for (lo, hi) in zip(period_edges[1:(end - 1)], period_edges[2:end])
]
hour = coalesce.(df[!, HOUR], NaN)
power = coalesce.(df[!, POWER], NaN)
sample_idx = 1:3:nrow(df)

# Mosaic pattern encoded via GridLayout spans (Makie has no string-mosaic
# parser, so spans are the native equivalent of "AAAAAA;BBBCCC;DDEEFF"):
#   row 1: A A A A A A   (wide overview — dominant)
#   row 2: B B B C C C   (two medium detail panels)
#   row 3: D D E E F F   (three small metric panels)
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1:6],
    "subplot-mosaic · julia · makie · anyplot.ai";
    fontsize = 22,
    color    = INK,
    font     = :bold,
    padding  = (0, 0, 8, 0),
)

chrome = (;
    backgroundcolor   = PAGE_BG,
    titlecolor        = INK,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
)

ax_overview = Axis(
    fig[2, 1:6];
    title        = "Household Power Draw — 24 Hours",
    titlesize    = 17,
    xlabel       = HOUR,
    ylabel       = POWER,
    xlabelsize   = 14,
    ylabelsize   = 14,
    xgridvisible = false,
    ygridcolor   = GRID_RGBA,
    chrome...,
)

ax_devices = Axis(
    fig[3, 1:3];
    title          = "Average Draw by Device",
    titlesize      = 15,
    ylabel         = DEVICE_KW,
    ylabelsize     = 14,
    xticklabelrotation = π / 6,
    xgridvisible   = false,
    ygridcolor     = GRID_RGBA,
    chrome...,
)

ax_temp = Axis(
    fig[3, 4:6];
    title       = "Temperature vs. Draw",
    titlesize   = 15,
    xlabel      = TEMP,
    ylabel      = POWER,
    xlabelsize  = 14,
    ylabelsize  = 14,
    xgridcolor  = GRID_RGBA,
    ygridcolor  = GRID_RGBA,
    chrome...,
)

ax_period = Axis(
    fig[4, 1:2];
    title          = "Draw by Period",
    titlesize      = 13,
    ylabel         = POWER,
    ylabelsize     = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xgridvisible   = false,
    ygridvisible   = false,
    chrome...,
)

ax_cost = Axis(
    fig[4, 3:4];
    title          = "Cumulative Cost",
    titlesize      = 13,
    xlabel         = HOUR,
    ylabel         = COST,
    xlabelsize     = 14,
    ylabelsize     = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xgridvisible   = false,
    ygridvisible   = false,
    chrome...,
)

ax_humidity = Axis(
    fig[4, 5:6];
    title          = "Humidity vs. Draw",
    titlesize      = 13,
    xlabel         = HUMIDITY,
    ylabel         = POWER,
    xlabelsize     = 14,
    ylabelsize     = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xgridvisible   = false,
    ygridvisible   = false,
    chrome...,
)

# A — wide overview: total draw with a band down to zero
band!(
    ax_overview, hour, zeros(nrow(df)), power;
    color = (IMPRINT_PALETTE[1], 0.12),
)
ylims!(ax_overview, 0, maximum(rows[!, POWER]) * 1.08)
lines!(ax_overview, hour, power; color = IMPRINT_PALETTE[1], linewidth = 2.5)

# B — medium detail: categorical bar, canonical Imprint order
barplot!(
    ax_devices, 1:nrow(devices), devices[!, DEVICE_KW];
    color = IMPRINT_PALETTE[mod1.(1:nrow(devices), length(IMPRINT_PALETTE))],
    strokewidth = 0.5, strokecolor = PAGE_BG,
)
ax_devices.xticks = (1:nrow(devices), devices[!, DEVICE])

# C — medium detail: scatter relationship, translucent against overplotting
scatter!(
    ax_temp, coalesce.(df[!, TEMP], NaN), power;
    color = (IMPRINT_PALETTE[6], 0.7), markersize = 9, strokewidth = 0,
)

# D — small metric panel: period bars
barplot!(
    ax_period, 1:length(period_labels), period_avg_draw;
    color = IMPRINT_PALETTE[1:length(period_labels)],
    strokewidth = 0.5, strokecolor = PAGE_BG,
)
ax_period.xticks = (1:length(period_labels), period_labels)

# E — small metric panel: cumulative cost trend
lines!(ax_cost, hour, coalesce.(df[!, COST], NaN); color = IMPRINT_PALETTE[7], linewidth = 2.0)

# F — small metric panel: sparse scatter (subsampled for a clean small panel)
scatter!(
    ax_humidity, coalesce.(df[sample_idx, HUMIDITY], NaN), power[sample_idx];
    color = IMPRINT_PALETTE[8], markersize = 8, strokewidth = 0,
)

rowsize!(fig.layout, 2, Relative(0.40))
rowsize!(fig.layout, 3, Relative(0.32))
rowsize!(fig.layout, 4, Relative(0.22))
colgap!(fig.layout, 20)
rowgap!(fig.layout, 22)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
