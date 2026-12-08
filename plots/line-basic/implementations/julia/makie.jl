# anyplot.ai
# line-basic: Basic Line Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const HOUR = "Hour of Day"           # role: x
const TEMPERATURE = "Temperature (°C)"  # role: y

# Data
# Hourly temperature readings over a single day (24 hourly samples).
Random.seed!(42)
hours = 0:23
phase = 2pi .* (hours .- 4.5) ./ 24
base_curve = 14 .- 8 .* cos.(phase) .- 1.0 .* sin.(2 .* phase)
temperatures = base_curve .+ randn(length(hours)) .* 0.6
df = DataFrame(HOUR => collect(hours), TEMPERATURE => temperatures)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str = "line-basic · julia · makie · anyplot.ai"

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = HOUR,
    ylabel             = TEMPERATURE,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (df[1:4:end, HOUR], string.(df[1:4:end, HOUR]) .* ":00"),
)

x = df[!, HOUR]
y = coalesce.(df[!, TEMPERATURE], NaN)
lines!(ax, x, y; color = BRAND, linewidth = 3.5)
scatter!(ax, x, y; color = BRAND, markersize = 10, strokewidth = 0)

y_lo, y_hi = extrema(skipmissing(df[!, TEMPERATURE]))
y_pad = 0.1 * (y_hi - y_lo)
xlims!(ax, minimum(x) - 0.5, maximum(x) + 0.5)
ylims!(ax, y_lo - y_pad, y_hi + y_pad)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
