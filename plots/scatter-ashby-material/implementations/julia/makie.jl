# anyplot.ai
# scatter-ashby-material: Ashby Material Selection Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Constants ---------------------------------------------------------------
# Performance indices of the guide lines: E/ρ = c (slope 1) and E^½/ρ = c (slope 2)
const GUIDE_STIFFNESS_TIE   = 1.0e-3
const GUIDE_STIFFNESS_PLATE = 1.1e-6

# Families whose label sits beside or below the region, clear of the overlapping neighbours
const LABEL_BELOW = ["Metals"]
const LABEL_RIGHT = ["Polymers"]

# Lower-triangular factor of a 2×2 covariance matrix [a b; b c]
function cholesky2(a, b, c)
    l11 = sqrt(a)
    l21 = b / l11
    return l11, l21, sqrt(c - l21^2)
end

# Columns: set these to your table's column names
const MATERIAL = "Material"                 # role: material
const FAMILY   = "Material family"          # role: family
const DENSITY  = "Density (kg/m³)"          # role: property_x
const MODULUS  = "Young's modulus (GPa)"    # role: property_y

# Data: replace this block with your own table, for example df = CSV.read("materials.csv", DataFrame)
Random.seed!(42)
families = ["Metals", "Polymers", "Ceramics", "Composites", "Elastomers", "Foams", "Natural Mat."]
fam_cx = [3.65, 3.08, 3.42, 3.20, 3.05, 1.80, 2.55]     # log10 density of each family centre
fam_cy = [2.10, 0.30, 2.40, 1.85, -1.80, -1.50, 0.90]   # log10 modulus of each family centre
fam_sx = [0.09, 0.10, 0.08, 0.09, 0.07, 0.25, 0.19]     # spread in log10 density
fam_sy = [0.23, 0.30, 0.25, 0.22, 0.36, 0.44, 0.27]     # spread in log10 modulus
fam_n  = [25, 20, 20, 15, 15, 15, 15]
materials = String[]
fams = String[]
dens = Float64[]
mods = Float64[]
for (i, fam) in enumerate(families)
    append!(dens, 10.0 .^ (fam_cx[i] .+ randn(fam_n[i]) .* fam_sx[i]))
    append!(mods, 10.0 .^ (fam_cy[i] .+ randn(fam_n[i]) .* fam_sy[i]))
    append!(fams, fill(fam, fam_n[i]))
    append!(materials, ["$fam $j" for j in 1:fam_n[i]])
end
df = DataFrame(MATERIAL => materials, FAMILY => fams, DENSITY => dens, MODULUS => mods)

# Plot: reads only df and the constants above
pts = dropmissing(df, [FAMILY, DENSITY, MODULUS])
groups = unique(pts[!, FAMILY])
color_of(i) = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]

# Family envelope: the covariance ellipse of a family's points in log10 space,
# scaled until it just encloses its farthest point
envelopes = map(groups) do g
    rows = pts[pts[!, FAMILY] .== g, :]
    lx = log10.(rows[!, DENSITY])
    ly = log10.(rows[!, MODULUS])
    mx, my = sum(lx) / length(lx), sum(ly) / length(ly)
    dx, dy = lx .- mx, ly .- my
    n = length(lx)
    l11, l21, l22 = cholesky2(sum(dx .^ 2) / n, sum(dx .* dy) / n, sum(dy .^ 2) / n)
    # Mahalanobis distance of every point, from solving L·z = (dx, dy)
    zx = dx ./ l11
    zy = (dy .- l21 .* zx) ./ l22
    reach = 1.12 * maximum(sqrt.(zx .^ 2 .+ zy .^ 2))
    angles = LinRange(0.0, 2π, 121)
    ex = [mx + reach * l11 * cos(a) for a in angles]
    ey = [my + reach * (l21 * cos(a) + l22 * sin(a)) for a in angles]
    (x = ex, y = ey, top = argmax(ey))
end

# Axis limits: a little outside every envelope, in log10 space
pad = 0.12
x_lo = minimum(minimum(e.x) for e in envelopes) - pad
x_hi = maximum(maximum(e.x) for e in envelopes) + 3pad
y_lo = minimum(minimum(e.y) for e in envelopes) - pad
y_hi = maximum(maximum(e.y) for e in envelopes) + 2pad

# Guide lines span the full density range
guide_x = 10.0 .^ LinRange(x_lo, x_hi, 300)
label_x = 10.0^(x_hi - 0.03)

title_str  = "Stiffness vs Weight · scatter-ashby-material · julia · makie · anyplot.ai"
title_size = max(13, round(Int, 20 * 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_size,
    titlecolor         = INK,
    xlabel             = DENSITY,
    ylabel             = MODULUS,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(red(INK), green(INK), blue(INK), 0.12),
    ygridcolor         = RGBAf(red(INK), green(INK), blue(INK), 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xscale             = log10,
    yscale             = log10,
)

xlims!(ax, 10.0^x_lo, 10.0^x_hi)
ylims!(ax, 10.0^y_lo, 10.0^y_hi)

# Guide lines of constant performance index, lighter than the family regions
for (c, power, label) in (
        (GUIDE_STIFFNESS_TIE, 1, "E/ρ = c"),
        (GUIDE_STIFFNESS_PLATE, 2, "E^½/ρ = c"),
    )
    # label at the right end, moved left where the line would leave the top of the axes
    x_lab = min(label_x, (10.0^(y_hi - 0.1) / c)^(1 / power))
    label_y = c * x_lab^power
    lines!(ax, guide_x, c .* guide_x .^ power;
        color     = INK_MUTED,
        linewidth = 1.5,
        linestyle = :dash,
    )
    text!(ax, x_lab, label_y;
        text     = label,
        fontsize = 13,
        color    = INK_MUTED,
        align    = (:right, :bottom),
    )
end

# Family regions first, so that no later fill tints the points of an earlier family
for (i, e) in enumerate(envelopes)
    clr = color_of(i)
    poly!(ax, Point2f.(10.0 .^ e.x, 10.0 .^ e.y);
        color       = RGBAf(red(clr), green(clr), blue(clr), 0.16),
        strokecolor = RGBAf(red(clr), green(clr), blue(clr), 0.85),
        strokewidth = 2,
    )
end

# Material points above every region
for (i, g) in enumerate(groups)
    rows = pts[pts[!, FAMILY] .== g, :]
    scatter!(ax, rows[!, DENSITY], rows[!, MODULUS];
        color       = color_of(i),
        markersize  = 11,
        strokecolor = PAGE_BG,
        strokewidth = 0.8,
    )
end

# Family labels just above the top of their region
for (i, e) in enumerate(envelopes)
    below = groups[i] in LABEL_BELOW
    right = groups[i] in LABEL_RIGHT
    k = below ? argmin(e.y) : right ? argmax(e.x) : e.top
    dx = right ? 0.03 : 0.0
    dy = below ? -0.03 : right ? 0.0 : 0.03
    text!(ax, 10.0^(e.x[k] + dx), 10.0^(e.y[k] + dy);
        text     = groups[i],
        fontsize = 15,
        font     = :bold,
        color    = INK,
        align    = below ? (:center, :top) : right ? (:left, :center) : (:center, :bottom),
    )
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
