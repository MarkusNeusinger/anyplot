# anyplot.ai
# scatter-ashby-material: Ashby Material Selection Chart
# Library: makie 0.24.16 | Julia 1.13.5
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
const GUIDE_STIFFNESS_TIE   = 1.0e-3
const GUIDE_STIFFNESS_PLATE = 1.1e-6

# Margin of a family region around its points, in log10 units (x: density, y: modulus)
const MARGIN_X = 0.05
const MARGIN_Y = 0.2

# Families whose label sits beside the region, clear of the overlapping neighbours
const LABEL_RIGHT = ["Polymers"]
const LABEL_LEFT  = ["Natural Mat."]
# Families whose label sits at the top of the region, to the left of its highest point
const LABEL_TOP_LEFT = ["Composites"]

# Side of a landmark's name relative to its point
const LANDMARK_ALIGN = Dict(
    "Steel"           => (:center, :bottom),
    "Lead"            => (:center, :bottom),
    "Balsa"           => (:left, :center),
    "PTFE"            => (:center, :bottom),
    "Tungsten"        => (:right, :center),
)

# Cross product of the turn o → a → b, the sign tells the direction of the turn
turn(o, a, b) = (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])

# Convex hull of 2D points (Andrew's monotone chain), counter-clockwise
function convex_hull(points)
    sorted = sort(unique(points))
    chain(pts) = foldl(pts; init = eltype(sorted)[]) do h, q
        while length(h) >= 2 && turn(h[end-1], h[end], q) <= 0
            pop!(h)
        end
        push!(h, q)
    end
    return vcat(chain(sorted)[1:end-1], chain(reverse(sorted))[1:end-1])
end

# Columns: set these to your table's column names
const MATERIAL = "Material"                 # role: material
const FAMILY   = "Material family"          # role: family
const DENSITY  = "Density (kg/m³)"          # role: property_x
const MODULUS  = "Young's modulus (GPa)"    # role: property_y
const LANDMARK = "Landmark"                 # role: landmark

# Data: replace this block with your own table, for example df = CSV.read("materials.csv", DataFrame)
# Typical handbook values: density in kg/m³, Young's modulus in GPa
table = [
    ("Metals", "Magnesium alloy", 1800, 45), ("Metals", "Beryllium", 1850, 287),
    ("Metals", "Aluminum", 2700, 70), ("Metals", "Titanium", 4500, 116),
    ("Metals", "Zirconium", 6500, 88), ("Metals", "Zinc", 7100, 105),
    ("Metals", "Cast iron", 7200, 170), ("Metals", "Tin", 7300, 50),
    ("Metals", "Steel", 7850, 210), ("Metals", "Stainless steel", 8000, 195),
    ("Metals", "Brass", 8500, 100), ("Metals", "Bronze", 8800, 110),
    ("Metals", "Nickel", 8900, 200), ("Metals", "Copper", 8960, 120),
    ("Metals", "Molybdenum", 10200, 330), ("Metals", "Silver", 10500, 83),
    ("Metals", "Lead", 11340, 16), ("Metals", "Tungsten", 19300, 410),
    ("Metals", "Gold", 19300, 79),
    ("Polymers", "Polyethylene (LDPE)", 920, 0.3), ("Polymers", "Polyethylene (HDPE)", 950, 0.8),
    ("Polymers", "Polypropylene", 900, 1.5), ("Polymers", "ABS", 1050, 2.3),
    ("Polymers", "Polystyrene", 1050, 3.2), ("Polymers", "PMMA", 1180, 3.0),
    ("Polymers", "Polycarbonate", 1200, 2.4), ("Polymers", "Nylon 66", 1140, 3.0),
    ("Polymers", "Epoxy", 1200, 3.0), ("Polymers", "PEEK", 1300, 3.6),
    ("Polymers", "PET", 1370, 2.8), ("Polymers", "PVC", 1400, 3.0),
    ("Polymers", "PTFE", 2170, 0.5),
    ("Ceramics", "Concrete", 2400, 30), ("Ceramics", "Porcelain", 2400, 70),
    ("Ceramics", "Fused silica", 2200, 72), ("Ceramics", "Soda-lime glass", 2500, 70),
    ("Ceramics", "Boron carbide", 2500, 450), ("Ceramics", "Silicon nitride", 3200, 310),
    ("Ceramics", "Silicon carbide", 3200, 410), ("Ceramics", "Diamond", 3500, 1050),
    ("Ceramics", "Magnesia", 3580, 300), ("Ceramics", "Alumina", 3900, 370),
    ("Ceramics", "Zirconia", 5700, 200),
    ("Composites", "Kevlar-epoxy", 1380, 40), ("Composites", "Carbon-epoxy (CFRP)", 1550, 70),
    ("Composites", "Carbon-epoxy (unidirectional)", 1600, 130), ("Composites", "Glass-epoxy", 1850, 25),
    ("Composites", "Glass-polyester (GFRP)", 1800, 20), ("Composites", "Aluminum-SiC", 2900, 110),
    ("Elastomers", "Butyl rubber", 920, 0.001), ("Elastomers", "Natural rubber", 920, 0.0015),
    ("Elastomers", "SBR", 940, 0.002), ("Elastomers", "Neoprene", 1230, 0.0015),
    ("Elastomers", "Silicone rubber", 1100, 0.003), ("Elastomers", "EVA", 940, 0.01),
    ("Elastomers", "Polyurethane elastomer", 1200, 0.02),
    ("Foams", "Flexible PU foam", 40, 0.0005), ("Foams", "Polystyrene foam", 30, 0.003),
    ("Foams", "Polyethylene foam", 35, 0.001), ("Foams", "Rigid PU foam", 130, 0.04),
    ("Foams", "PVC foam", 100, 0.1), ("Foams", "Aluminum foam", 300, 1.0),
    ("Natural Mat.", "Cork", 180, 0.03), ("Natural Mat.", "Leather", 900, 0.2),
    ("Natural Mat.", "Balsa", 150, 3.7), ("Natural Mat.", "Spruce", 450, 10),
    ("Natural Mat.", "Pine", 500, 9), ("Natural Mat.", "Teak", 650, 11),
    ("Natural Mat.", "Oak", 700, 12), ("Natural Mat.", "Ash", 700, 12),
    ("Natural Mat.", "Bamboo", 700, 20), ("Natural Mat.", "Beech", 720, 14),
    ("Natural Mat.", "Bone", 1900, 18),
]
landmarks = Set(keys(LANDMARK_ALIGN))
df = DataFrame(
    MATERIAL => [r[2] for r in table],
    FAMILY   => [r[1] for r in table],
    DENSITY  => [Float64(r[3]) for r in table],
    MODULUS  => [Float64(r[4]) for r in table],
    LANDMARK => [r[2] in landmarks for r in table],
)

# Plot: reads only df and the constants above
pts = dropmissing(df, [FAMILY, DENSITY, MODULUS])
groups = unique(pts[!, FAMILY])
color_of(i) = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]

# Family region: the convex hull of the points in log10 space, rounded by a small margin
angles = LinRange(0.0, 2π, 25)[1:end-1]
envelopes = map(groups) do g
    rows_g = pts[pts[!, FAMILY] .== g, :]
    around = [
        (log10(d) + MARGIN_X * cos(a), log10(m) + MARGIN_Y * sin(a))
        for (d, m) in zip(rows_g[!, DENSITY], rows_g[!, MODULUS]) for a in angles
    ]
    hull = convex_hull(around)
    (x = first.(hull), y = last.(hull), top = argmax(last.(hull)))
end

# Axis limits: a little outside every region, in log10 space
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
    xticks             = LogTicks(floor(Int, x_lo):ceil(Int, x_hi)),
    yticks             = LogTicks(floor(Int, y_lo):ceil(Int, y_hi)),
)

xlims!(ax, 10.0^x_lo, 10.0^x_hi)
ylims!(ax, 10.0^y_lo, 10.0^y_hi)

# Guide lines of constant performance index, lighter than the family regions
for (c, power, label) in (
        (GUIDE_STIFFNESS_TIE, 1, "E/ρ = c"),
        (GUIDE_STIFFNESS_PLATE, 2, "E^½/ρ = c"),
    )
    # label at the right end, moved left where the line would leave the top of the axes
    x_lab = min(label_x, (10.0^(y_hi - 0.25) / c)^(1 / power))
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
        offset   = (-8, 10),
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
    right = groups[i] in LABEL_RIGHT
    left = groups[i] in LABEL_LEFT
    top_left = groups[i] in LABEL_TOP_LEFT
    k = right ? argmax(e.x) : left ? argmin(e.x) : e.top
    dx = right ? 0.03 : left ? -0.03 : 0.0
    dy = left ? 0.1 : right ? 0.0 : 0.03
    text!(ax, 10.0^(e.x[k] + dx), 10.0^(e.y[k] + dy);
        text     = groups[i],
        fontsize = 15,
        font     = :bold,
        color    = INK,
        align    = right ? (:left, :center) : left ? (:right, :center) : top_left ? (:right, :bottom) : (:center, :bottom),
    )
end

# Names of a few well-known materials beside their points
for r in eachrow(pts[coalesce.(pts[!, LANDMARK], false), :])
    text!(ax, r[DENSITY], r[MODULUS];
        text     = r[MATERIAL],
        fontsize = 13,
        color    = INK,
        align    = get(LANDMARK_ALIGN, r[MATERIAL], (:left, :center)),
        offset   = let side = get(LANDMARK_ALIGN, r[MATERIAL], (:left, :center))
            (side[1] == :left ? 8 : side[1] == :right ? -8 : 0, side[2] == :bottom ? 8 : 0)
        end,
    )
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
