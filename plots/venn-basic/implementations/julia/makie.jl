# anyplot.ai
# venn-basic: Venn Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SET_A = "Python"       # role: set_a
const SET_B = "SQL"          # role: set_b
const SET_C = "JavaScript"   # role: set_c
const SIZE  = "Size"         # role: size

# Data: developer skill survey, one row per set and per overlap; replace with your own table
df = DataFrame(
    SET_A => [true, false, false, true, true, false, true],
    SET_B => [false, true, false, true, false, true, true],
    SET_C => [false, false, true, false, true, true, true],
    SIZE  => [145, 120, 95, 45, 35, 25, 15],
)

# Plot: reads only df and the constants above
set_cols = [SET_A, SET_B, SET_C]
flags = Matrix{Bool}(df[!, set_cols])
sizes = df[!, SIZE]
n_sets = length(set_cols)

# Inclusive size of the row flagging exactly the sets in `mask`
inclusive = Dict(Tuple(flags[i, :]) => sizes[i] for i in axes(flags, 1))
lookup(mask) = get(inclusive, Tuple(mask), 0)

# Exclusive count of every region by inclusion-exclusion over the inclusive rows
regions = [m for m in Iterators.product(fill([false, true], n_sets)...) if any(m)]
exclusive = Dict(
    m => sum((-1)^(sum(t) - sum(m)) * lookup(t) for t in regions if all(t .>= m))
    for m in regions
)
total = sum(values(exclusive))

# Circle geometry: area proportional to the set size (radius ~ sqrt)
set_sizes = [lookup([j == i for j in 1:n_sets]) for i in 1:n_sets]
radii = 1.6 .* sqrt.(set_sizes ./ maximum(set_sizes))
area_per_element = pi * radii[1]^2 / set_sizes[1]

# Area of the lens shared by two circles whose centers are d apart
function lens_area(r1, r2, d)
    d >= r1 + r2 && return 0.0
    d <= abs(r1 - r2) && return pi * min(r1, r2)^2
    return r1^2 * acos((d^2 + r1^2 - r2^2) / (2d * r1)) +
           r2^2 * acos((d^2 + r2^2 - r1^2) / (2d * r2)) -
           sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2)) / 2
end

# Center distance per pair: bisection until the lens area matches the pairwise intersection size
function pair_distance(i, j)
    target = area_per_element * lookup([k in (i, j) for k in 1:n_sets])
    lo, hi = abs(radii[i] - radii[j]), radii[i] + radii[j]
    for _ in 1:60
        mid_d = (lo + hi) / 2
        lens_area(radii[i], radii[j], mid_d) > target ? (lo = mid_d) : (hi = mid_d)
    end
    return (lo + hi) / 2
end

d_ab, d_ac, d_bc = pair_distance(1, 2), pair_distance(1, 3), pair_distance(2, 3)
cx = (d_ac^2 - d_bc^2 + d_ab^2) / (2 * d_ab)
cy = -sqrt(max(d_ac^2 - cx^2, 0.0))
centers = [Point2f(0, 0), Point2f(d_ab, 0), Point2f(cx, cy)]
centers = centers .- sum(centers) / n_sets

# Region label spot: centroid of the grid points that fall in exactly that region
gx = range(minimum(c[1] - r for (c, r) in zip(centers, radii)),
           maximum(c[1] + r for (c, r) in zip(centers, radii)); length = 400)
gy = range(minimum(c[2] - r for (c, r) in zip(centers, radii)),
           maximum(c[2] + r for (c, r) in zip(centers, radii)); length = 400)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title           = "venn-basic · julia · makie · anyplot.ai",
    titlesize       = 22,
    titlecolor      = INK,
    subtitle        = "Developers in a survey by the languages they use, $(total) altogether",
    subtitlesize    = 16,
    subtitlecolor   = INK_SOFT,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

for i in 1:n_sets
    poly!(ax, Circle(centers[i], radii[i]);
          color = (IMPRINT_PALETTE[i], 0.55), strokecolor = INK_SOFT, strokewidth = 2)
end

# Region counts with percentages, placed inside their regions
for m in regions
    xs = Float64[]
    ys = Float64[]
    for x in gx, y in gy
        inside = [(x - centers[i][1])^2 + (y - centers[i][2])^2 < radii[i]^2 for i in 1:n_sets]
        if Tuple(inside) == m
            push!(xs, x)
            push!(ys, y)
        end
    end
    isempty(xs) && continue
    pct = round(Int, 100 * exclusive[m] / total)
    text!(ax, sum(xs) / length(xs), sum(ys) / length(ys);
          text = "$(exclusive[m])\n($(pct)%)", color = INK, fontsize = 20,
          font = :bold, align = (:center, :center))
end

# Set names just outside their circles, pushed away from the middle of the diagram
mid = sum(centers) / n_sets
for i in 1:n_sets
    dir = centers[i] - mid
    dir = dir / sqrt(dir[1]^2 + dir[2]^2)
    pos = centers[i] + dir * (radii[i] + 0.3)
    text!(ax, pos[1], pos[2]; text = set_cols[i], color = INK, fontsize = 26,
          font = :bold, align = (:center, :center))
end

xlims!(ax, minimum(gx) - 0.5, maximum(gx) + 0.5)
ylims!(ax, minimum(gy) - 0.6, maximum(gy) + 0.35)

# --- Save ---------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
