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
const POS_X = "x (pc)"               # role: x
const POS_Y = "y (pc)"               # role: y
const POS_Z = "z (pc)"               # role: z
const PART  = "Part of the cluster"  # role: color

# Data
# Invented open cluster: a compact core of 160 stars within 7 pc of the center,
# and two tidal tails of 70 stars each that stretch along one diagonal through
# the center, the leading tail to low x, high y and high z, the trailing tail
# to the opposite side.
Random.seed!(42)
n_core, n_tail = 160, 70
tail_dir = [-0.62, 0.62, 0.48]                # leading tail; trailing tail mirrors it

draws = 3.2 .* randn(4 * n_core, 3)
inside = findall(i -> sqrt(sum(abs2, draws[i, :])) < 7, 1:size(draws, 1))
core = draws[inside[1:n_core], :]

function tail_stars(sign)
    t = 7 .+ 34 .* rand(n_tail) .^ 1.2        # distance along the tail, pc
    spread = 0.8 .+ 0.07 .* t                 # the tail widens away from the core
    pts = sign .* t * tail_dir' .+ spread .* randn(n_tail, 3)
    return clamp.(pts, -29.4, 29.4)
end

xyz = vcat(core, tail_stars(1), tail_stars(-1))
labels = vcat(fill("Core", n_core), fill("Leading tail", n_tail), fill("Trailing tail", n_tail))

df = DataFrame(POS_X => xyz[:, 1], POS_Y => xyz[:, 2], POS_Z => xyz[:, 3], PART => labels)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

azimuth, elevation = 1.275 * pi, 0.15 * pi
box_aspect = (1.4, 1.2, 1)
rows = dropmissing(df, [POS_X, POS_Y, POS_Z, PART])
lim = ceil(maximum(maximum(abs, rows[!, c]) for c in (POS_X, POS_Y, POS_Z)) / 10) * 10

ax = Axis3(
    fig[1, 1];
    title             = "Stars of an Open Cluster · scatter-3d · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = POS_X,
    ylabel            = POS_Y,
    zlabel            = POS_Z,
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
    azimuth           = azimuth,
    elevation         = elevation,
    aspect            = box_aspect,
    limits            = ((-lim, lim), (-lim, lim), (-lim, lim)),
    # the -30 of z would print over the 30 of y at the left corner of the box
    zticks            = -20:10:30,
)

x, y, z = rows[!, POS_X], rows[!, POS_Y], rows[!, POS_Z]

# Shadow of every star on the floor, one even faint gray
scatter!(ax, x, y, fill(-lim, length(z)); color = (INK_SOFT, 0.22), markersize = 9)

# Opaque stars, drawn far to near so that the nearer one lies on top
eye = [cos(azimuth) * cos(elevation), sin(azimuth) * cos(elevation), sin(elevation)]
depth = (hcat(x, y, z) ./ (2lim) .* collect(box_aspect)') * eye
order = sortperm(depth)
parts = unique(rows[!, PART])
part_index = [findfirst(==(p), parts) for p in rows[!, PART]]
scatter!(
    ax, x[order], y[order], z[order];
    color = IMPRINT_PALETTE[part_index[order]], markersize = 14,
    strokewidth = 0.5, strokecolor = PAGE_BG,
)

Legend(
    fig[1, 1],
    [MarkerElement(marker = :circle, color = IMPRINT_PALETTE[i], markersize = 14,
                   strokewidth = 0.5, strokecolor = PAGE_BG) for i in eachindex(parts)],
    parts, PART; framevisible = false, labelcolor = INK,
    labelsize = 12, titlecolor = INK, titlesize = 14,
    tellwidth = false, tellheight = false, halign = :right, valign = :center,
    margin = (0, 175, 0, 0),
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
