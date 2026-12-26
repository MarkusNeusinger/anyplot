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
const LABEL_SECTOR = 3     # ring values sit in the sector after this spoke (Loudness to Warmth)

# Columns: set these to your table's column names
const ATTRIBUTE = "Attribute"   # role: category
const SERIES = ["Chamber hall", "Symphony hall"]  # role: value

# Data: replace this block with your own table, for example df = CSV.read("ratings.csv", DataFrame)
# Two invented concert halls rated by listeners on six acoustic qualities, clockwise from the top
df = DataFrame(
    ATTRIBUTE => ["Clarity", "Intimacy", "Loudness", "Warmth", "Envelopment", "Reverberance"],
    SERIES[1] => [7.8, 7.3, 5.6, 3.6, 3.4, 2.7],
    SERIES[2] => [4.4, 3.4, 6.8, 6.6, 8.5, 7.5],
)

# Plot: reads only df and the constants above
categories = String.(df[!, ATTRIBUTE])
n = length(categories)
angles = [pi / 2 - 2 * pi * (i - 1) / n for i in 1:n]

# Rings at a regular 1-2-5 step that gives about five of them, up to the first ring above the data
top_value = maximum(maximum(skipmissing(df[!, s])) for s in SERIES)
raw_step = top_value / 5
magnitude = 10.0^floor(log10(raw_step))
step = magnitude * first(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
scale_max = ceil(top_value / step) * step
grid_levels = collect(step:step:scale_max)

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
    subtitle        = "Two concert halls, mean listener rating from 0 (very weak) to 10 (very strong)",
    subtitlesize    = 15,
    subtitlecolor   = INK_SOFT,
    aspect          = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -1.22 * scale_max, 1.22 * scale_max, -1.12 * scale_max, 1.12 * scale_max)

# Concentric gridline polygons
for level in grid_levels
    xs = [level * cos(a) for a in angles]
    ys = [level * sin(a) for a in angles]
    lines!(ax, [xs; xs[1]], [ys; ys[1]]; color = GRID, linewidth = 1.2)
end

# Radial spokes, one per category
for a in angles
    lines!(ax, [0.0, scale_max * cos(a)], [0.0, scale_max * sin(a)]; color = GRID, linewidth = 1.2)
end

# Category labels clear outside the last ring
label_radius = 1.08 * scale_max
for (i, cat) in enumerate(categories)
    a = angles[i]
    halign = cos(a) > 0.3 ? :left : (cos(a) < -0.3 ? :right : :center)
    valign = sin(a) > 0.9 ? :bottom : (sin(a) < -0.9 ? :top : :center)
    text!(ax, label_radius * cos(a), label_radius * sin(a); text = cat,
          fontsize = 17, color = INK, align = (halign, valign))
end

# Series polygons: all fills first, then every outline and corner dot on top, so no outline is tinted by a fill
corners = map(SERIES) do series
    present = findall(!ismissing, df[!, series])
    values = Float64.(df[present, series])
    [v * cos(a) for (v, a) in zip(values, angles[present])], [v * sin(a) for (v, a) in zip(values, angles[present])]
end
for (i, (xs, ys)) in enumerate(corners)
    poly!(ax, Point2f.(xs, ys); color = (IMPRINT_PALETTE[i], 0.2))
end
for (i, (xs, ys)) in enumerate(corners)
    lines!(ax, [xs; xs[1]], [ys; ys[1]]; color = IMPRINT_PALETTE[i], linewidth = 3.5, label = SERIES[i])
    scatter!(ax, xs, ys; color = IMPRINT_PALETTE[i], markersize = 12, strokewidth = 0)
end

# Ring values beside their rings, just inside each ring on the edge between two spokes, clear of both outlines
s1 = mod1(LABEL_SECTOR, n)
s2 = mod1(s1 + 1, n)
edge_mid = 0.55
edge_dir = [cos(angles[s2]) - cos(angles[s1]), sin(angles[s2]) - sin(angles[s1])]
inward = [-edge_dir[2], edge_dir[1]] ./ hypot(edge_dir...)
inward = inward[1] * cos((angles[s1] + angles[s2]) / 2) + inward[2] * sin((angles[s1] + angles[s2]) / 2) > 0 ? -inward : inward
for level in grid_levels
    px = level * ((1 - edge_mid) * cos(angles[s1]) + edge_mid * cos(angles[s2])) + 0.04 * scale_max * inward[1]
    py = level * ((1 - edge_mid) * sin(angles[s1]) + edge_mid * sin(angles[s2])) + 0.04 * scale_max * inward[2]
    text!(ax, px, py; text = string(Int(round(level))), fontsize = 15,
          color = INK_SOFT, align = (:center, :center), font = :bold)
end

Legend(fig[2, 1], ax; orientation = :horizontal, tellwidth = false, tellheight = true,
       labelsize = 16, labelcolor = INK, framevisible = false, padding = (0, 0, 0, 0))
rowgap!(fig.layout, 0)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
