# anyplot.ai
# ternary-basic: Basic Ternary Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 84/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID     = RGBAf(INK.r, INK.g, INK.b, 0.15)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const IRON     = "Iron (Fe)"        # role: component_a
const CHROMIUM = "Chromium (Cr)"    # role: component_b
const NICKEL   = "Nickel (Ni)"      # role: component_c

# Data: replace this block with your own table, for example df = CSV.read("alloys.csv", DataFrame)
Random.seed!(42)
n_alloys = 90
iron = 55.0 .+ 20.0 .* rand(n_alloys)
chromium = 8.0 .+ 12.0 .* rand(n_alloys)
df = DataFrame(IRON => iron, CHROMIUM => chromium, NICKEL => 100.0 .- iron .- chromium)

# Plot: reads only df and the constants above
# Barycentric -> Cartesian on an equilateral triangle of unit side:
# Iron = (0, 0), Chromium = (1, 0), Nickel = (0.5, sqrt(3)/2)
height = sqrt(3) / 2
fe, cr, ni = (coalesce.(df[!, c], NaN) for c in (IRON, CHROMIUM, NICKEL))  # missing cell -> NaN, no point drawn
total = fe .+ cr .+ ni
pts = Point2f.((cr .+ 0.5 .* ni) ./ total, height .* ni ./ total)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title            = "ternary-basic · julia · makie · anyplot.ai",
    titlesize        = 22,
    titlecolor       = INK,
    backgroundcolor  = PAGE_BG,
    aspect           = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

# Triangle outline
lines!(ax, Point2f[(0.0, 0.0), (1.0, 0.0), (0.5, height), (0.0, 0.0)];
       color = INK_SOFT, linewidth = 2.0)

# Grid lines at 20% intervals, three families each parallel to one edge,
# batched into one linesegments! call.
grid_pts = Point2f[]
for t in 0.2:0.2:0.8
    # constant iron (parallel to the chromium-nickel edge)
    push!(grid_pts, Point2f(1 - t, 0.0), Point2f(0.5 * (1 - t), height * (1 - t)))
    # constant chromium (parallel to the iron-nickel edge)
    push!(grid_pts, Point2f(t, 0.0), Point2f(t + 0.5 * (1 - t), height * (1 - t)))
    # constant nickel (parallel to the iron-chromium edge)
    push!(grid_pts, Point2f(0.5 * t, height * t), Point2f(1 - 0.5 * t, height * t))
end
linesegments!(ax, grid_pts; color = GRID, linewidth = 1.0)

# Vertex labels, offset outward from the centroid
centroid = (0.5, sqrt(3) / 6)
for (vx, vy, label) in [(0.0, 0.0, IRON), (1.0, 0.0, CHROMIUM), (0.5, height, NICKEL)]
    dx, dy = vx - centroid[1], vy - centroid[2]
    d = sqrt(dx^2 + dy^2)
    text!(ax, vx + 0.14 * dx / d, vy + 0.14 * dy / d;
          text = label, color = INK, fontsize = 16, align = (:center, :center))
end

# Edge tick labels, each edge scales one component:
# bottom edge reads chromium (rising to the right), right edge reads nickel
# (rising upward), left edge reads iron (rising downward).
for t in 0.2:0.2:0.8
    text!(ax, t, -0.035; text = string(round(Int, t * 100)),
          color = INK_SOFT, fontsize = 13, align = (:center, :top))
    text!(ax, 1 - 0.5 * t + 0.03, height * t; text = string(round(Int, t * 100)),
          color = INK_SOFT, fontsize = 13, align = (:left, :center))
    text!(ax, 0.5 * t - 0.03, height * t; text = string(round(Int, (1 - t) * 100)),
          color = INK_SOFT, fontsize = 13, align = (:right, :center))
end

# Single series in Imprint position 1; fill alpha < 1 keeps overlaps readable
scatter!(ax, pts; color = (IMPRINT_PALETTE[1], 0.85), markersize = 12,
         strokewidth = 1.0, strokecolor = PAGE_BG)

xlims!(ax, -0.22, 1.22)
ylims!(ax, -0.12, 1.06)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
