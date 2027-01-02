# anyplot.ai
# contour-basic: Basic Contour Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint diverging ramp (fields): blue (cold) ↔ page color (0 °C) ↔ matte red (warm), midpoint flips with the theme
const IMPRINT_DIV = cgrad([colorant"#4467A3", PAGE_BG, colorant"#AE3030"])

# Columns: set these to your table's column names
const LON     = "Longitude (°E)"             # role: x
const LAT     = "Latitude (°N)"              # role: y
const ANOMALY = "Temperature Anomaly (°C)"   # role: z

# Data: replace this block with your own table, for example df = CSV.read("anomaly.csv", DataFrame)
# Surface temperature anomaly (°C relative to a 30-year climatology mean) on an 80 x 80 grid
grid = LinRange(-5.0, 5.0, 80)
df = DataFrame(
    LON => [xi for yi in grid for xi in grid],
    LAT => [yi for yi in grid for xi in grid],
    ANOMALY => [
        2.0 * exp(-0.5 * ((xi - 2.0)^2 + (yi - 1.5)^2)) -
        2.0 * exp(-0.5 * ((xi + 2.0)^2 + (yi + 1.5)^2)) +
        0.5 * sin(xi) * cos(yi)
        for yi in grid for xi in grid
    ],
)

# Plot: reads only df and the constants above
xs = sort(unique(skipmissing(df[!, LON])))
ys = sort(unique(skipmissing(df[!, LAT])))
xi = Dict(v => i for (i, v) in enumerate(xs))
yi = Dict(v => i for (i, v) in enumerate(ys))
z = fill(NaN, length(xs), length(ys))
for r in eachrow(dropmissing(df, [LON, LAT, ANOMALY]))
    z[xi[r[LON]], yi[r[LAT]]] = r[ANOMALY]
end
peak = maximum(abs, filter(!isnan, z))
mag = 10.0^floor(log10(peak))
step = mag * (peak / mag < 3 ? 0.5 : peak / mag < 6 ? 1.0 : 2.0)
lim = ceil(peak / step) * step
levels = collect(-lim:step:lim)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "contour-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = LON,
    ylabel             = LAT,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xticks             = LinearTicks(11),
    yticks             = LinearTicks(11),
    xgridvisible       = false,
    ygridvisible       = false,
)

xlims!(ax, extrema(xs)...)
ylims!(ax, extrema(ys)...)

# Filled contours
cf = contourf!(ax, xs, ys, z;
    levels   = levels,
    colormap = IMPRINT_DIV,
)

# Contour lines overlay
contour!(ax, xs, ys, z;
    levels    = levels,
    color     = RGBAf(INK.r, INK.g, INK.b, 0.35f0),
    linewidth = 0.8,
)

# Colorbar
Colorbar(fig[1, 2], cf;
    label          = ANOMALY,
    labelcolor     = INK,
    labelsize      = 16,
    tickcolor      = INK_SOFT,
    ticklabelcolor = INK_SOFT,
    ticklabelsize  = 12,
    ticks          = levels,
    width          = 20,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
