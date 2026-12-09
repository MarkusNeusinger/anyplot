# anyplot.ai
# wireframe-3d-basic: Basic 3D Wireframe Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint sequential ramp for colored lines (marks stops), per theme
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# --- Columns ----------------------------------------------------------------
const X_COL = "X"  # role: x
const Y_COL = "Y"  # role: y
const Z_COL = "Z"  # role: z

# Data
# Damped ripple z = sin(0.55 r) / (r + 1) on a 20 x 20 grid, one row per grid point
grid_points = collect(range(-10, 10; length = 20))
df = DataFrame(
    X_COL => repeat(grid_points; outer = length(grid_points)),
    Y_COL => repeat(grid_points; inner = length(grid_points)),
)
radius = hypot.(df[!, X_COL], df[!, Y_COL])
df[!, Z_COL] = sin.(0.55 .* radius) ./ (radius .+ 1)

# Plot
xs = sort(unique(skipmissing(df[!, X_COL])))
ys = sort(unique(skipmissing(df[!, Y_COL])))
z = fill(NaN, length(xs), length(ys))  # z[i, j] at (xs[i], ys[j]); gaps stay NaN
for row in eachrow(df)
    (ismissing(row[X_COL]) || ismissing(row[Y_COL]) || ismissing(row[Z_COL])) && continue
    z[searchsortedfirst(xs, row[X_COL]), searchsortedfirst(ys, row[Y_COL])] = row[Z_COL]
end
zlimits = extrema(filter(!isnan, z))

title_text = "wireframe-3d-basic · julia · makie · anyplot.ai"
title_fontsize = round(Int, 20 * min(1.0, 67 / length(title_text)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title             = title_text,
    titlesize         = title_fontsize,
    titlecolor        = INK,
    xlabel            = X_COL,
    ylabel            = Y_COL,
    zlabel            = Z_COL,
    xlabelsize        = 16,
    ylabelsize        = 16,
    zlabelsize        = 16,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    zticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    zlabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    zticklabelcolor   = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xspinecolor_1     = INK_SOFT,
    yspinecolor_1     = INK_SOFT,
    zspinecolor_1     = INK_SOFT,
    xspinecolor_2     = INK_SOFT,
    yspinecolor_2     = INK_SOFT,
    zspinecolor_2     = INK_SOFT,
    xspinecolor_3     = INK_SOFT,
    yspinecolor_3     = INK_SOFT,
    zspinecolor_3     = INK_SOFT,
    xypanelcolor      = PAGE_BG,
    xzpanelcolor      = PAGE_BG,
    yzpanelcolor      = PAGE_BG,
    azimuth           = deg2rad(45 + 90),
    elevation         = deg2rad(30),
    aspect            = (1, 1, 0.6),
)

# Mesh lines in both directions; each vertex colored by its z value
for j in eachindex(ys)
    lines!(ax, xs, fill(ys[j], length(xs)), z[:, j];
        color = z[:, j], colormap = IMPRINT_SEQ, colorrange = zlimits, linewidth = 1.6)
end
for i in eachindex(xs)
    lines!(ax, fill(xs[i], length(ys)), ys, z[i, :];
        color = z[i, :], colormap = IMPRINT_SEQ, colorrange = zlimits, linewidth = 1.6)
end

Colorbar(
    fig[1, 2];
    colormap          = IMPRINT_SEQ,
    limits            = zlimits,
    label             = Z_COL,
    labelsize         = 16,
    labelcolor        = INK,
    ticklabelsize     = 12,
    ticklabelcolor    = INK_SOFT,
    tickcolor         = INK_SOFT,
    topspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    rightspinecolor   = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
