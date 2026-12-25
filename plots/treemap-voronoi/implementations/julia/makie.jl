# anyplot.ai
# treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Printf
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_DARK = colorant"#1A1A17"   # label ink on light fills
const INK_LIGHT = colorant"#F0EFE8"  # label ink on dark fills

# Imprint palette: one hue per group, its items in shades of that hue
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const LAYOUT_SEED = 7          # fixed seed: the same table always gives the same layout
const LAYOUT_ITERATIONS = 600  # weighted Lloyd steps per level
const CIRCLE_SIDES = 240       # the bounding circle is drawn as a many-sided polygon
const LABEL_MIN_SHARE = 0.015  # cells below this share of the circle stay unlabeled
const LABEL_MAX_SIZE = 0.045   # label font sizes in data units of the unit circle
const LABEL_MIN_SIZE = 0.024

# Polygon helpers: a polygon is a vector of (x, y) tuples, counter-clockwise
poly_area(p) = 0.5 * sum(p[i][1] * p[mod1(i + 1, end)][2] - p[mod1(i + 1, end)][1] * p[i][2] for i in eachindex(p); init = 0.0)

function poly_centroid(p)
    a = poly_area(p)
    cx = sum((p[i][1] + p[mod1(i + 1, end)][1]) * (p[i][1] * p[mod1(i + 1, end)][2] - p[mod1(i + 1, end)][1] * p[i][2]) for i in eachindex(p))
    cy = sum((p[i][2] + p[mod1(i + 1, end)][2]) * (p[i][1] * p[mod1(i + 1, end)][2] - p[mod1(i + 1, end)][1] * p[i][2]) for i in eachindex(p))
    return (cx / (6a), cy / (6a))
end

# Keep the part of a convex polygon where nx * x + ny * y <= c (one half-plane cut)
function clip_halfplane(p, nx, ny, c)
    out = Tuple{Float64, Float64}[]
    for i in eachindex(p)
        a, b = p[i], p[mod1(i + 1, length(p))]
        fa, fb = nx * a[1] + ny * a[2] - c, nx * b[1] + ny * b[2] - c
        fa <= 0 && push!(out, a)
        if (fa < 0 && fb > 0) || (fa > 0 && fb < 0)
            t = fa / (fa - fb)
            push!(out, (a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2])))
        end
    end
    return out
end

# Width of a convex polygon along the horizontal line at height y (0 when the line misses it)
function chord_width(p, y)
    xs = Float64[]
    for i in eachindex(p)
        a, b = p[i], p[mod1(i + 1, length(p))]
        (a[2] - y) * (b[2] - y) <= 0 && a[2] != b[2] && push!(xs, a[1] + (y - a[2]) / (b[2] - a[2]) * (b[1] - a[1]))
    end
    return isempty(xs) ? 0.0 : maximum(xs) - minimum(xs)
end

# Power-diagram cell of every seed inside a convex region: one half-plane per other seed
function power_cells(region, seeds, weights)
    cells = Vector{Vector{Tuple{Float64, Float64}}}(undef, length(seeds))
    for i in eachindex(seeds)
        cell = region
        for j in eachindex(seeds)
            j == i && continue
            length(cell) < 3 && break
            (xi, yi), (xj, yj) = seeds[i], seeds[j]
            c = (xj^2 + yj^2 - weights[j]) - (xi^2 + yi^2 - weights[i])
            cell = clip_halfplane(cell, 2(xj - xi), 2(yj - yi), c)
        end
        cells[i] = cell
    end
    return cells
end

# Iterative weighted Voronoi layout: seeds move to their centroids (Lloyd) and the
# weights grow or shrink each cell toward its target area
function voronoi_layout(region, values, rng)
    n = length(values)
    n == 1 && return [region]
    total = poly_area(region)
    target = values ./ sum(values) .* total
    xs, ys = first.(region), last.(region)
    seeds = Tuple{Float64, Float64}[]
    while length(seeds) < n
        q = (minimum(xs) + rand(rng) * (maximum(xs) - minimum(xs)), minimum(ys) + rand(rng) * (maximum(ys) - minimum(ys)))
        all(((region[mod1(k + 1, end)][1] - region[k][1]) * (q[2] - region[k][2]) - (region[mod1(k + 1, end)][2] - region[k][2]) * (q[1] - region[k][1])) > 0 for k in eachindex(region)) && push!(seeds, q)
    end
    weights = fill(total / n * 0.05, n)
    cells = power_cells(region, seeds, weights)
    for _ in 1:LAYOUT_ITERATIONS
        areas = [length(c) >= 3 ? poly_area(c) : 0.0 for c in cells]
        seeds = [areas[i] > 0 ? poly_centroid(cells[i]) : seeds[i] for i in 1:n]
        weights = [max(weights[i] * clamp(target[i] / max(areas[i], 1e-12), 0.85, 1.18), 1e-10) for i in 1:n]
        # a seed stays inside its own cell only while no neighbour outweighs it by more than their squared distance
        for i in 1:n, j in 1:n
            i == j && continue
            d2 = (seeds[i][1] - seeds[j][1])^2 + (seeds[i][2] - seeds[j][2])^2
            excess = weights[i] - weights[j] - d2
            if excess > 0
                weights[i] -= excess / 2 + 1e-12
                weights[j] += excess / 2
            end
        end
        cells = power_cells(region, seeds, weights)
    end
    return cells
end

# Columns: set these to your table's column names
const DISCIPLINE = "Discipline"            # role: group
const SESSION = "Session type"             # role: item
const HOURS = "Training hours per season"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("training.csv", DataFrame)
df = DataFrame(
    DISCIPLINE => [
        "Bike", "Bike", "Bike", "Bike", "Bike",
        "Run", "Run", "Run", "Run", "Run",
        "Swim", "Swim", "Swim", "Swim",
        "Strength", "Strength", "Strength",
        "Mobility", "Mobility", "Mobility",
        "Racing", "Racing",
    ],
    SESSION => [
        "Endurance rides", "Long rides", "Indoor trainer", "Intervals", "Brick sessions",
        "Easy runs", "Long runs", "Tempo runs", "Track intervals", "Trail runs",
        "Endurance sets", "Technique drills", "Open water", "Sprint sets",
        "Gym circuits", "Core work", "Plyometrics",
        "Yoga", "Stretching", "Foam rolling",
        "Races", "Race-pace rehearsals",
    ],
    HOURS => [120, 82, 56, 44, 21, 70, 42, 26, 18, 14, 46, 31, 19, 12, 29, 20, 8, 22, 17, 10, 16, 9],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DISCIPLINE, SESSION, HOURS])
groups = unique(rows[!, DISCIPLINE])
group_rows = [findall(==(g), rows[!, DISCIPLINE]) for g in groups]
group_totals = [sum(rows[r, HOURS]) for r in group_rows]
grand_total = sum(group_totals)

circle = [(cos(t), sin(t)) for t in range(0, 2π; length = CIRCLE_SIDES + 1)[1:(end - 1)]]
rng = Xoshiro(LAYOUT_SEED)
group_cells = voronoi_layout(circle, group_totals, rng)
item_cells = [voronoi_layout(group_cells[g], rows[group_rows[g], HOURS], rng) for g in eachindex(groups)]

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = "Triathlon Season Training Volume · treemap-voronoi · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    subtitle = @sprintf("%d training hours by discipline and session type · cell area = share of the season", round(Int, grand_total)),
    subtitlesize = 15,
    subtitlecolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -1.03, 1.03, -1.03, 1.03)

for g in eachindex(groups)
    base = IMPRINT_PALETTE[g]
    base_lch = convert(LCHab, base)
    k = length(group_rows[g])
    # shades of the group's hue, the largest item darkest; the same colours in both themes
    order = sortperm(rows[group_rows[g], HOURS]; rev = true)
    shades = Vector{RGB{Float64}}(undef, k)
    for (rank, idx) in enumerate(order)
        offset = k == 1 ? 0.0 : -10 + 26 * (rank - 1) / (k - 1)
        shades[idx] = convert(RGB{Float64}, LCHab(clamp(base_lch.l + offset, 20, 92), base_lch.c * (1 - 0.25 * max(offset, 0) / 16), base_lch.h))
    end
    for (i, cell) in enumerate(item_cells[g])
        length(cell) < 3 && continue
        poly!(ax, Point2f.(cell); color = shades[i], strokecolor = PAGE_BG, strokewidth = 1.6)
        r = group_rows[g][i]
        share = rows[r, HOURS] / grand_total
        share < LABEL_MIN_SHARE && continue
        cx, cy = poly_centroid(cell)
        name = rows[r, SESSION]
        # font size in data units, shrunk until the name fits the cell's width above and below the centre
        size = min(LABEL_MAX_SIZE, sqrt(share) * 0.3)
        room = minimum(chord_width(cell, cy + dy) for dy in (-size, 0.0, size))
        size_one = min(size, 0.9 * room / (0.58 * length(name)))
        words = split(name)
        if size_one >= LABEL_MIN_SIZE
            size, shown, two_lines = size_one, name, false
        else
            # a name too long for one line goes on two, split at the space that balances the lines
            length(words) < 2 && continue
            cut = argmin([abs(length(join(words[1:k], " ")) - length(join(words[(k + 1):end], " "))) for k in 1:(length(words) - 1)])
            first_line, second_line = join(words[1:cut], " "), join(words[(cut + 1):end], " ")
            shown, two_lines = first_line * "\n" * second_line, true
            room = minimum(chord_width(cell, cy + dy) for dy in (-1.8size, -0.9size, 0.0, 0.9size, 1.8size))
            size = min(size, 0.9 * room / (0.58 * max(length(first_line), length(second_line))))
            size < LABEL_MIN_SIZE && continue
        end
        fill_lum = 0.2126 * shades[i].r^2.2 + 0.7152 * shades[i].g^2.2 + 0.0722 * shades[i].b^2.2
        label_ink = fill_lum > 0.2 ? INK_DARK : INK_LIGHT
        # the name block (one or two lines) and the share line are centred together on the cell centroid
        lift = two_lines ? -0.5size : 0.0
        text!(ax, cx, cy + 0.08size + lift; text = shown, align = (:center, :bottom), fontsize = size, markerspace = :data, color = label_ink, font = :bold, lineheight = 1.0)
        text!(ax, cx, cy - 0.08size + lift; text = @sprintf("%.1f%%", 100 * share), align = (:center, :top), fontsize = 0.9size, markerspace = :data, color = label_ink)
    end
end
for cell in group_cells
    poly!(ax, Point2f.(cell); color = :transparent, strokecolor = PAGE_BG, strokewidth = 6)
end
lines!(ax, Point2f.(vcat(circle, circle[1:1])); color = INK_SOFT, linewidth = 1.5)

Legend(
    fig[2, 1],
    [PolyElement(color = IMPRINT_PALETTE[g], strokecolor = PAGE_BG) for g in eachindex(groups)],
    [@sprintf("%s  %.0f%%", groups[g], 100 * group_totals[g] / grand_total) for g in eachindex(groups)],
    DISCIPLINE;
    orientation = :horizontal,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 16,
    titlesize = 16,
    patchsize = (26, 18),
    colgap = 22,
    tellwidth = false,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
