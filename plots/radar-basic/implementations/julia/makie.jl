# anyplot.ai
# radar-basic: Basic Radar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID     = RGBAf(INK.r, INK.g, INK.b, 0.15)

# Imprint palette: all eight positions, one per series in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const SCALE_MAX = 100.0                       # the 0-100 rating scale
const GRID_LEVELS = [20, 40, 60, 80, 100]     # regular gridline intervals

# Columns: set these to your table's column names
const ATTRIBUTE = "Attribute"   # role: category
const PLAYERS = ["Player A", "Player B"]  # role: value

# Data: replace this block with your own table, for example df = CSV.read("ratings.csv", DataFrame)
# Two soccer players compared across six performance attributes
attributes = ["Speed", "Passing", "Shooting", "Defense", "Stamina", "Vision"]
df = DataFrame(
    ATTRIBUTE => attributes,
    PLAYERS[1] => [88.0, 72.0, 90.0, 65.0, 78.0, 82.0],
    PLAYERS[2] => [75.0, 85.0, 68.0, 88.0, 90.0, 70.0],
)

# Plot: reads only df and the constants above
categories = String.(df[!, ATTRIBUTE])
n = length(categories)
angles = [pi / 2 - 2 * pi * (i - 1) / n for i in 1:n]

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "radar-basic · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    aspect          = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -1.45 * SCALE_MAX, 1.45 * SCALE_MAX, -1.22 * SCALE_MAX, 1.48 * SCALE_MAX)

# Concentric gridline polygons
for level in GRID_LEVELS
    xs = [level * cos(a) for a in angles]
    ys = [level * sin(a) for a in angles]
    lines!(ax, [xs; xs[1]], [ys; ys[1]]; color = GRID, linewidth = 1.2)
end

# Radial spokes, one per category
for a in angles
    lines!(ax, [0.0, SCALE_MAX * cos(a)], [0.0, SCALE_MAX * sin(a)]; color = GRID, linewidth = 1.2)
end

# Category labels at the outer edge
label_radius = 1.18 * SCALE_MAX
for (i, cat) in enumerate(categories)
    a = angles[i]
    halign = cos(a) > 0.3 ? :left : (cos(a) < -0.3 ? :right : :center)
    text!(ax, label_radius * cos(a), label_radius * sin(a); text = cat,
          fontsize = 15, color = INK, align = (halign, :center))
end

# Series polygons: filled with transparency, closed back to the first point
for (i, player) in enumerate(PLAYERS)
    present = findall(!ismissing, df[!, player])
    values = Float64.(df[present, player])
    xs = [v * cos(a) for (v, a) in zip(values, angles[present])]
    ys = [v * sin(a) for (v, a) in zip(values, angles[present])]
    color = IMPRINT_PALETTE[i]
    poly!(ax, Point2f.([xs; xs[1]], [ys; ys[1]]);
          color = (color, 0.25), strokecolor = color, strokewidth = 3, label = player)
    scatter!(ax, xs, ys; color = color, markersize = 14, strokewidth = 0)
end

# Gridline value labels along the top spoke, drawn last with a page-colored halo so strokes never run through the digits
for level in GRID_LEVELS
    text!(ax, 6, Float64(level); text = string(level), fontsize = 13,
          color = PAGE_BG, align = (:left, :center), font = :bold,
          strokewidth = 6, strokecolor = PAGE_BG)
    text!(ax, 6, Float64(level); text = string(level), fontsize = 13,
          color = INK_SOFT, align = (:left, :center), font = :bold)
end

Legend(fig[2, 1], ax; orientation = :horizontal, tellwidth = false, tellheight = true,
       labelsize = 14, labelcolor = INK, framevisible = false, padding = (0, 0, 0, 0))
rowgap!(fig.layout, 0)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
