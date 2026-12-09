# anyplot.ai
# contour-filled: Filled Contour Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint diverging ramp for fields: the midpoint is the page color
const ANYPLOT_DIV_FIELDS = cgrad([colorant"#AE3030", PAGE_BG, colorant"#4467A3"])

# Columns: set these to your table's column names
const LON = "Longitude offset (°)"        # role: x
const LAT = "Latitude offset (°)"         # role: y
const PRESSURE = "Pressure anomaly (hPa)" # role: z

# Data
# Replace this block with your own table, for example df = CSV.read("pressure.csv", DataFrame)
# Sea-level pressure anomaly over a synthetic regional grid: a high-pressure
# ridge and a low-pressure trough embedded in gentle background wave activity.
lon = range(-6.0, 6.0, length = 90)
lat = range(-4.0, 4.0, length = 70)
df = DataFrame(
    LON => [x for x in lon for y in lat],
    LAT => [y for x in lon for y in lat],
    PRESSURE => [
        9.0 * exp(-((x - 2.2)^2 + (y - 1.4)^2) / 6.0) -
        7.5 * exp(-((x + 2.6)^2 + (y + 1.0)^2) / 4.5) +
        1.2 * sin(x / 1.6) * cos(y / 1.8)
        for x in lon for y in lat
    ],
)

# Plot
# Rebuild the grid matrix from the long table
rows = dropmissing(df, [LON, LAT])
xs = Float64.(sort(unique(rows[!, LON])))
ys = Float64.(sort(unique(rows[!, LAT])))
grid = fill(NaN, length(xs), length(ys))
grid[CartesianIndex.(indexin(rows[!, LON], xs), indexin(rows[!, LAT], ys))] .= coalesce.(rows[!, PRESSURE], NaN)

z_max = maximum(abs, skipmissing(df[!, PRESSURE]))
# Round, evenly stepped levels centred on 0 (about 12 bands): a nice step from the data's
# magnitude, a band edge every step and a labelled tick every second step
raw_step = z_max / 6
step_unit = 10.0^floor(log10(raw_step))
level_step = step_unit * argmin(m -> abs(m - raw_step / step_unit), [1.0, 1.5, 2.0, 3.0, 5.0, 10.0])
z_lim = max(round(z_max / (2 * level_step)) * 2 * level_step, 2 * level_step)
levels = -z_lim:level_step:z_lim

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "contour-filled · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = LON,
    ylabel            = LAT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
)

cf = contourf!(
    ax, xs, ys, grid;
    levels = levels,
    colormap = ANYPLOT_DIV_FIELDS,
    extendlow = :auto,
    extendhigh = :auto,
)

contour!(
    ax, xs, ys, grid;
    levels = levels,
    color = (INK, 0.35),
    linewidth = 1.0,
)

Colorbar(
    fig[1, 2], cf;
    label          = PRESSURE,
    ticks          = -z_lim:(2 * level_step):z_lim,
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.85))

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
