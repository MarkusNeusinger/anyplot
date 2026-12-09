# anyplot.ai
# scatter-3d: 3D Scatter Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID        = RGBAf(INK.r, INK.g, INK.b, 0.15)

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Columns -----------------------------------------------------------------
const VIBRATION   = "Vibration (mm/s)"    # role: x
const TEMPERATURE = "Temperature (°C)"    # role: y
const PRESSURE    = "Pressure (bar)"      # role: z
const MODE        = "Operating mode"      # role: color

# Data
# Sensor readings from a machine feature space, forming three clusters by
# operating mode. Idle and Normal overlap in vibration/temperature; pressure
# is what separates them.
Random.seed!(42)
n_per_mode = 60
modes = ["Idle", "Normal", "Stress"]
centers = [(1.0, 55.0, 1.2), (1.5, 58.0, 3.0), (6.5, 92.0, 4.6)]
spreads = [(0.4, 3.5, 0.2), (0.45, 3.5, 0.3), (0.7, 5.0, 0.4)]

vibration = Float64[]
temperature = Float64[]
pressure = Float64[]
mode_names = String[]

for (i, (cx, cy, cz)) in enumerate(centers)
    sx, sy, sz = spreads[i]
    append!(vibration, cx .+ sx .* randn(n_per_mode))
    append!(temperature, cy .+ sy .* randn(n_per_mode))
    append!(pressure, cz .+ sz .* randn(n_per_mode))
    append!(mode_names, fill(modes[i], n_per_mode))
end

df = DataFrame(
    VIBRATION => vibration,
    TEMPERATURE => temperature,
    PRESSURE => pressure,
    MODE => mode_names,
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title             = "scatter-3d · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = VIBRATION,
    ylabel            = TEMPERATURE,
    zlabel            = PRESSURE,
    xlabelsize        = 14,
    ylabelsize        = 14,
    zlabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    zlabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    zticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    zticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    ztickcolor        = INK_SOFT,
    xspinecolor_1     = INK_SOFT, xspinecolor_2 = INK_SOFT, xspinecolor_3 = INK_SOFT,
    yspinecolor_1     = INK_SOFT, yspinecolor_2 = INK_SOFT, yspinecolor_3 = INK_SOFT,
    zspinecolor_1     = INK_SOFT, zspinecolor_2 = INK_SOFT, zspinecolor_3 = INK_SOFT,
    xgridcolor        = GRID,
    ygridcolor        = GRID,
    zgridcolor        = GRID,
    xypanelvisible    = false,
    xzpanelcolor      = ELEVATED_BG,
    yzpanelcolor      = ELEVATED_BG,
    backgroundcolor   = PAGE_BG,
    azimuth           = 1.275 * pi,
    elevation         = 0.15 * pi,
    aspect            = (1.4, 1.2, 1),
)

groups = unique(skipmissing(df[!, MODE]))
for (i, name) in enumerate(groups)
    rows = df[coalesce.(df[!, MODE] .== name, false), :]
    scatter!(
        ax, rows[!, VIBRATION], rows[!, TEMPERATURE], rows[!, PRESSURE];
        color = (IMPRINT_PALETTE[i], 0.85), markersize = 14,
        strokewidth = 0.5, strokecolor = PAGE_BG, label = name,
    )
end

Legend(
    fig[1, 1], ax, MODE; framevisible = false, labelcolor = INK,
    labelsize = 12, titlecolor = INK, titlesize = 14,
    tellwidth = false, tellheight = false, halign = :right, valign = :center,
    margin = (0, 175, 0, 0),
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
