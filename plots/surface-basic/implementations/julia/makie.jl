# anyplot.ai
# surface-basic: Basic 3D Surface Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Walls of the Axis3 box: a faint ink tint over the page, so a near-zero
# surface cell (page-colored midpoint) still reads against them.
const WALL = THEME == "light" ? colorant"#EBE9E0" : colorant"#262622"

# Imprint diverging fields ramp — the surface fills colored cells and the wave
# field oscillates around z=0, so the midpoint is the page color
# (default-style-guide.md "Continuous Data").
const IMPRINT_DIV = cgrad([colorant"#AE3030", PAGE_BG, colorant"#4467A3"])

# Columns: set these to your table's column names
const X_COL = "x"                # role: x
const Y_COL = "y"                # role: y
const Z_COL = "Amplitude (z)"    # role: z

# Data: replace this block with your own table, for example df = CSV.read("surface.csv", DataFrame)
# Damped standing-wave field z = sin(x)*cos(y)*exp(-r^2 * decay), one row per grid point.
# Deterministic, no RNG needed.
grid = range(-6, 6, length = 45)
df = DataFrame(
    X_COL => [xi for xi in grid for yi in grid],
    Y_COL => [yi for xi in grid for yi in grid],
    Z_COL => [sin(xi) * cos(yi) * exp(-0.05 * (xi^2 + yi^2)) for xi in grid for yi in grid],
)

# Plot: reads only df and the constants above
x = sort(unique(df[!, X_COL]))
y = sort(unique(df[!, Y_COL]))
z = fill(NaN, length(x), length(y))
for r in eachrow(df)
    z[searchsortedfirst(x, r[X_COL]), searchsortedfirst(y, r[Y_COL])] = coalesce(r[Z_COL], NaN)
end
zmax = maximum(filter(!isnan, z))

title_str = "surface-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = X_COL,
    ylabel             = Y_COL,
    zlabel             = Z_COL,
    xlabelsize         = 14,
    ylabelsize         = 14,
    zlabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    zlabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    zticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    zticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    ztickcolor         = INK_SOFT,
    xspinecolor_1      = INK_SOFT,
    yspinecolor_1      = INK_SOFT,
    zspinecolor_1      = INK_SOFT,
    xspinecolor_2      = INK_SOFT,
    yspinecolor_2      = INK_SOFT,
    zspinecolor_2      = INK_SOFT,
    xspinecolor_3      = INK_SOFT,
    yspinecolor_3      = INK_SOFT,
    zspinecolor_3      = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xypanelcolor       = WALL,
    xzpanelcolor       = WALL,
    yzpanelcolor       = WALL,
    backgroundcolor    = PAGE_BG,
    aspect             = (1, 1, 0.6),
    azimuth            = 1.25 * pi,
    elevation          = 0.18 * pi,
    protrusions        = (40, 40, 10, 40),
    viewmode           = :stretch,
)

surf = surface!(ax, x, y, z; colormap = IMPRINT_DIV, colorrange = (-zmax, zmax))

Colorbar(
    fig[1, 2], surf;
    label = Z_COL, width = 22,
    labelcolor = INK, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, rightspinecolor = INK_SOFT,
    topspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.88))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
