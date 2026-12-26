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

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Columns -----------------------------------------------------------------
const X_POS = "x (pc)"                  # role: x
const Y_POS = "y (pc)"                  # role: y
const Z_POS = "z (pc)"                  # role: z
const PART  = "Part of the cluster"     # role: color

# Data
# 300 invented stars of an open cluster: a dense core and two tidal tails that
# stretch out to opposite corners of the box and cross the picture.
Random.seed!(42)
tip = [-26.0, 24.0, 22.0]              # far end of the leading tail
bend = [6.0, 5.0, -9.0]                # sideways bow of the tails

xs = Float64[]
ys = Float64[]
zs = Float64[]
parts = String[]

for _ in 1:160
    u = randn(3)
    p = u ./ sqrt(sum(abs2, u)) .* (7 * rand()^0.7)
    push!(xs, p[1]); push!(ys, p[2]); push!(zs, p[3]); push!(parts, "Core")
end
for (name, sign) in (("Leading tail", 1.0), ("Trailing tail", -1.0)), _ in 1:70
    t = 0.25 + 0.75 * rand()^0.8
    p = sign .* (t .* tip .+ sin(pi * t) .* bend) .+ (1.0 + 2.0 * t) .* randn(3)
    push!(xs, p[1]); push!(ys, p[2]); push!(zs, p[3]); push!(parts, name)
end

df = DataFrame(X_POS => xs, Y_POS => ys, Z_POS => zs, PART => parts)

# Plot
rows = dropmissing(df, [X_POS, Y_POS, Z_POS, PART])
parts_list = unique(rows[!, PART])
group = [findfirst(==(p), parts_list) for p in rows[!, PART]]

# One shared scale on all three axes, so the cluster keeps its true shape
lo = minimum(minimum(rows[!, c]) for c in (X_POS, Y_POS, Z_POS))
hi = maximum(maximum(rows[!, c]) for c in (X_POS, Y_POS, Z_POS))
pad = 0.04 * (hi - lo)
limits = (lo - pad, hi + pad)

AZIMUTH = 1.25 * pi
ELEVATION = 0.2 * pi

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
    xlabelsize        = 16,
    ylabelsize        = 16,
    zlabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    zlabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
    zticklabelsize    = 13,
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
    xypanelcolor      = ELEVATED_BG,
    xzpanelcolor      = ELEVATED_BG,
    yzpanelcolor      = ELEVATED_BG,
    backgroundcolor   = PAGE_BG,
    azimuth           = AZIMUTH,
    elevation         = ELEVATION,
    aspect            = (1, 1, 1),
    limits            = (limits, limits, limits),
)

# Shadows on the floor: one even faint gray, drawn first so every star lies above
shadow_color = RGBf(
    0.8 * ELEVATED_BG.r + 0.2 * INK.r,
    0.8 * ELEVATED_BG.g + 0.2 * INK.g,
    0.8 * ELEVATED_BG.b + 0.2 * INK.b,
)
scatter!(
    ax, rows[!, X_POS], rows[!, Y_POS], fill(limits[1], nrow(rows));
    color = shadow_color, markersize = 12, strokewidth = 0,
)

# Stars, farthest first, so a nearer star covers a farther one
view_dir = (cos(AZIMUTH) * cos(ELEVATION), sin(AZIMUTH) * cos(ELEVATION), sin(ELEVATION))
depth = view_dir[1] .* rows[!, X_POS] .+ view_dir[2] .* rows[!, Y_POS] .+ view_dir[3] .* rows[!, Z_POS]
order = sortperm(depth)
scatter!(
    ax, rows[order, X_POS], rows[order, Y_POS], rows[order, Z_POS];
    color = IMPRINT_PALETTE[group[order]], markersize = 13,
    strokewidth = 0.6, strokecolor = PAGE_BG,
)

Legend(
    fig[1, 2],
    [MarkerElement(marker = :circle, color = IMPRINT_PALETTE[i], markersize = 14,
                   strokewidth = 0.6, strokecolor = PAGE_BG) for i in eachindex(parts_list)],
    parts_list, PART;
    framevisible = false, labelcolor = INK, labelsize = 14,
    titlecolor = INK, titlesize = 16, valign = :center,
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
