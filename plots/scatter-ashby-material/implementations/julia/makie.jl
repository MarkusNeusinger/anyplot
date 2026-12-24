# anyplot.ai
# scatter-ashby-material: Ashby Material Selection Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-24

using CairoMakie
using Colors
using DataFrames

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
const GUIDE_STIFFNESS_TIE   = 0.01
const GUIDE_STIFFNESS_PLATE = 4.0e-6

# Margin of a family region around its points, in decades of density and modulus
const MARGIN_X = 0.05
const MARGIN_Y = 0.16

# Where a landmark name sits relative to its point; the default is to the right
const LABEL_SIDE = Dict(
    "Magnesium alloy" => :below, "Titanium" => :below, "Tungsten" => :left,
    "Steel" => :above, "Alumina" => :right, "Concrete" => :right, "Soda-lime glass" => :below,
    "CFRP" => :above, "HDPE" => :left, "Silicone rubber" => :right,
    "Balsa" => :left, "Cork" => :below, "Bamboo" => :right, "Rigid PU foam" => :right,
)
# Families whose label sits beside or below the region, clear of the overlapping neighbours
const LABEL_BELOW = ["Metals"]
const LABEL_RIGHT = ["Polymers"]

# Convex hull of 2-D points (Andrew's monotone chain), counter-clockwise
function convex_hull(points)
    p = sort(unique(points))
    length(p) < 3 && return p
    turn(o, a, b) = (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])
    chain(seq) = foldl(seq; init = eltype(p)[]) do h, q
        while length(h) >= 2 && turn(h[end-1], h[end], q) <= 0
            pop!(h)
        end
        push!(h, q)
    end
    lower, upper = chain(p), chain(reverse(p))
    return vcat(lower[1:end-1], upper[1:end-1])
end

# Columns: set these to your table's column names
const MATERIAL = "Material"                 # role: material
const FAMILY   = "Material family"          # role: family
const DENSITY  = "Density (kg/m³)"          # role: property_x
const MODULUS  = "Young's modulus (GPa)"    # role: property_y
const LANDMARK = "Named on the plot"        # role: landmark

# Data: replace this block with your own table, for example df = CSV.read("materials.csv", DataFrame)
# Typical rounded handbook values: density in kg/m³, Young's modulus in GPa
materials = [
    # name, family, density, modulus, landmark
    ("Magnesium alloy", "Metals", 1740, 45, true),
    ("Aluminum", "Metals", 2700, 70, false),
    ("Titanium", "Metals", 4500, 116, true),
    ("Tin", "Metals", 7300, 50, false),
    ("Cast iron", "Metals", 7200, 110, false),
    ("Steel", "Metals", 7850, 210, true),
    ("Stainless steel", "Metals", 8000, 193, false),
    ("Brass", "Metals", 8500, 100, false),
    ("Nickel", "Metals", 8900, 200, false),
    ("Copper", "Metals", 8960, 130, false),
    ("Silver", "Metals", 10500, 83, false),
    ("Lead", "Metals", 11340, 16, false),
    ("Gold", "Metals", 19300, 79, false),
    ("Tungsten", "Metals", 19300, 411, true),
    ("HDPE", "Polymers", 950, 0.8, true),
    ("Polypropylene", "Polymers", 900, 1.5, false),
    ("PTFE", "Polymers", 2170, 0.5, false),
    ("Polystyrene", "Polymers", 1050, 3.0, false),
    ("PMMA", "Polymers", 1180, 3.0, false),
    ("Nylon 6", "Polymers", 1140, 2.8, false),
    ("PVC", "Polymers", 1400, 3.0, false),
    ("Epoxy", "Polymers", 1200, 3.0, false),
    ("PEEK", "Polymers", 1300, 3.7, false),
    ("Polycarbonate", "Polymers", 1200, 2.4, false),
    ("Diamond", "Ceramics", 3520, 1050, false),
    ("Boron carbide", "Ceramics", 2520, 450, false),
    ("Silicon carbide", "Ceramics", 3200, 410, false),
    ("Alumina", "Ceramics", 3900, 370, true),
    ("Silicon nitride", "Ceramics", 3200, 310, false),
    ("Zirconia", "Ceramics", 6000, 205, false),
    ("Soda-lime glass", "Ceramics", 2500, 70, true),
    ("Porcelain", "Ceramics", 2400, 70, false),
    ("Concrete", "Ceramics", 2400, 30, true),
    ("Brick", "Ceramics", 2000, 15, false),
    ("CFRP", "Composites", 1550, 70, true),
    ("Carbon fibre, unidirectional", "Composites", 1600, 125, false),
    ("Kevlar-epoxy", "Composites", 1350, 40, false),
    ("Aluminum-SiC", "Composites", 2900, 110, false),
    ("GFRP", "Composites", 1900, 25, false),
    ("Natural rubber", "Elastomers", 920, 0.0015, false),
    ("Butyl rubber", "Elastomers", 920, 0.001, false),
    ("Silicone rubber", "Elastomers", 1100, 0.002, true),
    ("Neoprene", "Elastomers", 1250, 0.0012, false),
    ("Nitrile rubber", "Elastomers", 1000, 0.004, false),
    ("EVA", "Elastomers", 940, 0.01, false),
    ("Polyurethane elastomer", "Elastomers", 1200, 0.025, false),
    ("Aluminum foam", "Foams", 300, 1.0, false),
    ("PVC foam", "Foams", 100, 0.07, false),
    ("Phenolic foam", "Foams", 100, 0.05, false),
    ("Rigid PU foam", "Foams", 60, 0.05, true),
    ("Polystyrene foam", "Foams", 30, 0.004, false),
    ("Flexible PU foam", "Foams", 50, 0.0005, false),
    ("Bone", "Natural materials", 1900, 18, false),
    ("Bamboo", "Natural materials", 700, 20, true),
    ("Oak", "Natural materials", 700, 12, false),
    ("Pine", "Natural materials", 500, 10, false),
    ("Spruce", "Natural materials", 450, 10, false),
    ("Balsa", "Natural materials", 160, 4, true),
    ("Leather", "Natural materials", 950, 0.2, false),
    ("Cork", "Natural materials", 180, 0.03, true),
]
df = DataFrame(
    MATERIAL => [m[1] for m in materials],
    FAMILY => [m[2] for m in materials],
    DENSITY => Float64[m[3] for m in materials],
    MODULUS => Float64[m[4] for m in materials],
    LANDMARK => Bool[m[5] for m in materials],
)

# Plot: reads only df and the constants above
pts = dropmissing(df, [FAMILY, DENSITY, MODULUS])
groups = unique(pts[!, FAMILY])
color_of(i) = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]

# Family envelope: the convex hull of a family's points in log10 space, rounded
# by a small margin (every point grows into a little ellipse before the hull)
rim = [(MARGIN_X * cos(a), MARGIN_Y * sin(a)) for a in LinRange(0.0, 2π, 25)[1:end-1]]
envelopes = map(groups) do g
    rows = pts[pts[!, FAMILY] .== g, :]
    centres = [(log10(d), log10(m)) for (d, m) in zip(rows[!, DENSITY], rows[!, MODULUS])]
    hull = convex_hull([(cx + rx, cy + ry) for (cx, cy) in centres for (rx, ry) in rim])
    ex, ey = first.(hull), last.(hull)
    (x = [ex; ex[1]], y = [ey; ey[1]], top = argmax(ey))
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

# Tick at every power of ten inside the limits, labeled 10ⁿ
decade_ticks(lo, hi) = (
    [10.0^k for k in ceil(Int, lo):floor(Int, hi)],
    [rich("10", superscript(string(k))) for k in ceil(Int, lo):floor(Int, hi)],
)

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
    xticks             = decade_ticks(x_lo, x_hi),
    yticks             = decade_ticks(y_lo, y_hi),
)

xlims!(ax, 10.0^x_lo, 10.0^x_hi)
ylims!(ax, 10.0^y_lo, 10.0^y_hi)

# Guide lines of constant performance index, lighter than the family regions
for (c, power, label) in (
        (GUIDE_STIFFNESS_TIE, 1, "E/ρ = c"),
        (GUIDE_STIFFNESS_PLATE, 2, "E^½/ρ = c"),
    )
    # label at the right end, moved left where the line would leave the top of the axes
    x_lab = min(label_x, (10.0^(y_hi - 0.3) / c)^(1 / power))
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
        markersize  = 9,
        strokecolor = PAGE_BG,
        strokewidth = 0.8,
    )
end

# Names of the well-known materials, beside their points
side_align = Dict(:left => (:right, :center), :right => (:left, :center),
                  :above => (:center, :bottom), :below => (:center, :top))
side_shift = Dict(:left => (-7, 0), :right => (7, 0), :above => (0, 6), :below => (0, -6))
for r in eachrow(pts[coalesce.(pts[!, LANDMARK], false), :])
    side = get(LABEL_SIDE, r[MATERIAL], :right)
    text!(ax, r[DENSITY], r[MODULUS];
        text     = r[MATERIAL],
        fontsize = 13,
        color    = INK_SOFT,
        align    = side_align[side],
        offset   = side_shift[side],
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
