# anyplot.ai
# stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 84/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const BACK_TO_BACK_SIDES = 2  # the back-to-back form has one group on each side of the stems

# Columns: set these to your table's column names
const POINTS = "Points scored"  # role: value
const VENUE = "Venue"           # role: group

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
home = [66, 71, 74, 77, 78, 79, 82, 83, 85, 85, 86, 88, 89,
        91, 92, 94, 94, 96, 97, 99, 101, 103, 104, 108, 112]
away = [48, 61, 63, 64, 67, 68, 69, 72, 72, 73, 75, 76, 78,
        79, 81, 83, 84, 84, 87, 88, 90, 93, 95, 98, 102]
df = DataFrame(
    POINTS => vcat(home, away),
    VENUE => vcat(fill("Home games", length(home)), fill("Away games", length(away))),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [POINTS, VENUE])
values = Float64.(rows[!, POINTS])
groups = unique(rows[!, VENUE])

# Leaf unit: a power of ten so that the stems step by ten leaf units across the range
span = maximum(values) - minimum(values)
leaf_unit = 10.0^(floor(Int, log10(max(span, 1e-12))) - 1)
scaled = round.(Int, values ./ leaf_unit)  # values finer than the leaf unit are rounded first
stems = collect(fld(minimum(scaled), 10):fld(maximum(scaled), 10))  # empty stems stay in place

leaves_of(g) = [sort([mod(s, 10) for (s, v) in zip(scaled, rows[!, VENUE]) if v == g && fld(s, 10) == st])
                for st in stems]
leaf_rows = [leaves_of(g) for g in groups]
max_leaves = [max(1, maximum(length.(lr))) for lr in leaf_rows]

# Layout in digit cells: two groups sit back to back, otherwise every group reads to the right
back_to_back = length(groups) == BACK_TO_BACK_SIDES
stem_label(st) = string(st)
stem_cells = maximum(length.(stem_label.(stems))) + 1
gap = 1.0
if back_to_back
    sides = [(-1, -stem_cells / 2 - gap), (1, stem_cells / 2 + gap)]
else
    starts = stem_cells / 2 + gap .+ cumsum([0.0; max_leaves[1:end-1] .+ 2 * gap])
    sides = [(1, s) for s in starts]
end
left_edge = back_to_back ? sides[1][2] - max_leaves[1] - gap : -stem_cells / 2 - gap
right_edge = sides[end][2] + max_leaves[end] + gap
n_rows = length(stems)

# Digit size: fit the widest row and the number of stems into the axis area
cells_across = right_edge - left_edge
digit_size = min(44.0, 1400 / (cells_across * 0.9), 560 / (n_rows + 2.5))
visible_cells = 1540 / (digit_size * 0.9)  # one digit cell is a little wider than a digit
x_center = (left_edge + right_edge) / 2

title = "Points per Game, Home vs Away · stem-leaf-basic · julia · makie · anyplot.ai"
title_size = round(Int, 20 * min(1.0, 67 / length(title)))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = title_size,
    titlecolor = INK,
    titlegap = 18,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

ys = -(1:n_rows)
text!(ax, fill(0.0, n_rows), ys; text = stem_label.(stems), align = (:center, :center),
      fontsize = digit_size, color = INK, font = :bold)

divider_x = back_to_back ? [-stem_cells / 2, stem_cells / 2] : [stem_cells / 2]
for dx in divider_x
    lines!(ax, [dx, dx], [-0.4, -n_rows - 0.6]; color = INK_SOFT, linewidth = 2.5)
end

for (k, g) in enumerate(groups)
    dir, origin = sides[k]
    color = IMPRINT_PALETTE[k]
    xs = Float64[]
    yv = Float64[]
    digits = String[]
    for (r, lv) in enumerate(leaf_rows[k]), (j, leaf) in enumerate(lv)
        push!(xs, origin + dir * (j - 0.5))
        push!(yv, -r)
        push!(digits, string(leaf))
    end
    text!(ax, xs, yv; text = digits, align = (:center, :center), fontsize = digit_size, color = color)
    text!(ax, origin, 0.25; text = string(g), align = (dir < 0 ? :right : :left, :center),
          fontsize = 22, color = color, font = :bold)
end

# Reading key, taken from the first leaf of the data
first_scaled = scaled[1]
key_stem, key_leaf = fld(first_scaled, 10), mod(first_scaled, 10)
key_value = first_scaled * leaf_unit
key_text = leaf_unit >= 1 ? @sprintf("%.0f", key_value) : string(round(key_value; digits = ceil(Int, -log10(leaf_unit))))
text!(ax, left_edge + 0.2, -n_rows - 1.2;
      text = "Key: $(key_stem) | $(key_leaf) = $(key_text) $(lowercase(POINTS))",
      align = (:left, :center), fontsize = 18, color = INK_SOFT)

xlims!(ax, x_center - visible_cells / 2, x_center + visible_cells / 2)
ylims!(ax, -n_rows - 1.7, 0.8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
