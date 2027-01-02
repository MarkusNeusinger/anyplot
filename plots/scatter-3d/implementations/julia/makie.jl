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
const X_POS = "x (pc)"                # role: x
const Y_POS = "y (pc)"                # role: y
const Z_POS = "z (pc)"                # role: z
const PART  = "Part of the cluster"   # role: color

# Data
# 300 invented stars of an open cluster: a compact core and two tidal tails
# that stretch to opposite corners of the box, so the tails cross the picture.
Random.seed!(42)
n_core, n_tail = 160, 70
lead_dir = [-1.0, 0.85, 0.75] ./ 1.5

dirs = randn(n_core, 3)
dirs ./= sqrt.(sum(abs2, dirs; dims = 2))
core = dirs .* (7 .* cbrt.(rand(n_core)))

tail(sign) = begin
    t = 6 .+ 37 .* rand(n_tail) .^ 0.8
    sign .* (t * lead_dir') .+ (0.5 .+ 0.07 .* t) .* randn(n_tail, 3)
end
pos = clamp.(vcat(core, tail(1), tail(-1)), -29, 29)

df = DataFrame(
    X_POS => pos[:, 1],
    Y_POS => pos[:, 2],
    Z_POS => pos[:, 3],
    PART => vcat(fill("Core", n_core), fill("Leading tail", n_tail), fill("Trailing tail", n_tail)),
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title             = "Stars of an Open Cluster · scatter-3d · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = X_POS,
    ylabel            = Y_POS,
    zlabel            = Z_POS,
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
    azimuth           = 1.25 * pi,
    elevation         = 0.15 * pi,
    aspect            = (1, 1, 1),
    limits            = (-30, 30, -30, 30, -30, 30),
    xticks            = -30:10:30,
    yticks            = -30:10:30,
    zticks            = -30:10:30,
)

# Floor shadow: every star projected onto the floor, one even faint gray.
scatter!(
    ax, df[!, X_POS], df[!, Y_POS], fill(-30.0, nrow(df));
    color = RGBAf(0.5, 0.5, 0.5, 0.22), markersize = 14,
)

# One opaque layer drawn far to near, so the nearer star lies on top.
groups = unique(skipmissing(df[!, PART]))
eye = [cos(1.25 * pi) * cos(0.15 * pi), sin(1.25 * pi) * cos(0.15 * pi), sin(0.15 * pi)]
depth = Matrix(df[!, [X_POS, Y_POS, Z_POS]]) * eye
order = sortperm(depth)
star_colors = [IMPRINT_PALETTE[findfirst(==(p), groups)] for p in df[order, PART]]
scatter!(
    ax, df[order, X_POS], df[order, Y_POS], df[order, Z_POS];
    color = star_colors, markersize = 14, strokewidth = 0.5, strokecolor = PAGE_BG,
)

Legend(
    fig[1, 1],
    [MarkerElement(color = IMPRINT_PALETTE[i], marker = :circle, markersize = 14,
                   strokewidth = 0.5, strokecolor = PAGE_BG) for i in eachindex(groups)],
    collect(groups), PART;
    framevisible = false, labelcolor = INK,
    labelsize = 12, titlecolor = INK, titlesize = 14,
    tellwidth = false, tellheight = false, halign = :right, valign = :center,
    margin = (0, 175, 0, 0),
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
