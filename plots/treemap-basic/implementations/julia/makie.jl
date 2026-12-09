# anyplot.ai
# treemap-basic: Basic Treemap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 88/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens -----------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEV_BG  = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3",
    colorant"#BD8233", colorant"#AE3030", colorant"#2ABCCD",
    colorant"#954477", colorant"#99B314",
]

# Constants ------------------------------------------------------------------
# Layout canvas of the treemap in layout units (16:9, like the figure).
const TM_W = 16.0
const TM_H = 9.0

# Squarified treemap layout (Bruls, Huizing & van Wijk, 2000): pure layout
# helpers, the plot itself stays top-level and top-down below.
function row_worst_ratio(row, side)
    s  = sum(row)
    mx = maximum(row)
    mn = minimum(row)
    max((side^2 * mx) / s^2, s^2 / (side^2 * mn))
end

function row_rects(row, x, y, w, h)
    s = sum(row)
    out = NTuple{4,Float64}[]
    if w >= h
        # Wide container: carve a vertical column (width = s/h, full height)
        # and stack items top-to-bottom inside it.
        col_w = s / h
        cy = y
        for v in row
            rh = v / col_w
            push!(out, (x, cy, col_w, rh))
            cy += rh
        end
    else
        # Tall container: carve a horizontal band (height = s/w, full width)
        # and lay items left-to-right inside it.
        row_h = s / w
        cx = x
        for v in row
            rw = v / row_h
            push!(out, (cx, y, rw, row_h))
            cx += rw
        end
    end
    out
end

function squarify(values, x, y, w, h)
    remaining = Float64.(values)
    rects = NTuple{4,Float64}[]
    row = Float64[]
    cx, cy, cw, ch = x, y, w, h
    while !isempty(remaining)
        side  = min(cw, ch)
        trial = vcat(row, remaining[1])
        if isempty(row) || row_worst_ratio(trial, side) <= row_worst_ratio(row, side)
            push!(row, popfirst!(remaining))
        else
            append!(rects, row_rects(row, cx, cy, cw, ch))
            s = sum(row)
            if cw >= ch
                col_w = s / ch
                cx += col_w
                cw -= col_w
            else
                row_h = s / cw
                cy += row_h
                ch -= row_h
            end
            row = Float64[]
        end
    end
    if !isempty(row)
        append!(rects, row_rects(row, cx, cy, cw, ch))
    end
    rects
end

# Label ink chosen per-tile by relative luminance of the fill -- keeps text
# legible whether the tile sits at full category saturation or a light tint.
function contrast_ink(c)
    0.2126 * red(c) + 0.7152 * green(c) + 0.0722 * blue(c) > 0.5 ?
        colorant"#1A1A17" : colorant"#FAF8F1"
end

# Intra-category rank tint via perceptually uniform LCHab lightness lift
# toward a fixed ceiling (never the theme background), so a given rank
# renders the identical color in both light and dark PNGs -- only the
# surrounding chrome is allowed to flip.
function tint_lightness(base::RGB, frac::Float64)
    lch      = convert(LCHab, base)
    target_l = min(lch.l + 32.0, 92.0)
    l        = lch.l + frac * (target_l - lch.l)
    convert(RGB, LCHab(l, lch.c, lch.h))
end

# Columns: set these to your table's column names
const TEAM        = "Team"          # role: category
const APPLICATION = "Application"   # role: subcategory
const STORAGE     = "Storage (TB)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("storage.csv", DataFrame)
df = DataFrame(
    TEAM => [
        "Engineering", "Engineering", "Engineering",
        "Data & Analytics", "Data & Analytics", "Data & Analytics",
        "Product Design", "Product Design",
        "Marketing", "Marketing",
        "Customer Support",
    ],
    APPLICATION => [
        "CI/CD Artifacts", "Build Caches", "Container Registry",
        "Data Warehouse", "ML Model Store", "Log Archive",
        "Asset Library", "Prototype Files",
        "Campaign Media", "Video Archive",
        "Ticket Attachments",
    ],
    STORAGE => [82.0, 54.0, 39.0, 96.0, 61.0, 45.0, 28.0, 17.0, 33.0, 22.0, 43.0],
)

# Plot: reads only df and the constants above ---------------------------------
rows = dropmissing(df, [TEAM, APPLICATION, STORAGE])

# Categories ranked by their total, largest first (ties keep the data's order)
teams      = unique(rows[!, TEAM])
cat_totals = [sum(rows[rows[!, TEAM] .== t, STORAGE]) for t in teams]
order      = sortperm(cat_totals; rev = true)
teams      = teams[order]
cat_totals = cat_totals[order]

area  = TM_W * TM_H
scale = area / sum(cat_totals)

top_rects = squarify(cat_totals .* scale, 0.0, 0.0, TM_W, TM_H)

# Sub-rectangles reuse the same global `scale`, so each team's children
# tile its parent rectangle exactly (their values sum to the parent's total).
leaf_rects  = NTuple{4,Float64}[]
leaf_colors = RGB[]
leaf_names  = String[]
leaf_values = Float64[]

for (i, team) in enumerate(teams)
    cx, cy, cw, ch = top_rects[i]
    subs       = rows[rows[!, TEAM] .== team, :]
    base       = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    sub_order  = sortperm(subs[!, STORAGE]; rev = true)
    sub_names  = subs[!, APPLICATION][sub_order]
    sub_values = subs[!, STORAGE][sub_order]
    subrects   = squarify(sub_values .* scale, cx, cy, cw, ch)

    for (j, rect) in enumerate(subrects)
        tint = nrow(subs) > 1 ? (j - 1) / (nrow(subs) - 1) : 0.0
        push!(leaf_rects, rect)
        push!(leaf_colors, tint_lightness(base, tint))
        push!(leaf_names, sub_names[j])
        push!(leaf_values, sub_values[j])
    end
end

# Title scaled to fit when prefixed with a descriptive subtitle.
title_text    = "Cloud Storage Usage by Team · treemap-basic · julia · makie · anyplot.ai"
title_default = 20
title_size = length(title_text) > 67 ?
    max(round(Int, title_default * 67 / length(title_text)), 13) :
    title_default

fig = Figure(size = (1600, 900), backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title           = title_text,
    titlesize       = title_size,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

# Leaf tiles: fill color encodes the team (hue) and rank within it
# (lightness), with a page-bg hairline separating adjacent tiles.
leaf_polys = [Rect2f(x, y, w, h) for (x, y, w, h) in leaf_rects]
poly!(ax, leaf_polys; color = leaf_colors, strokecolor = PAGE_BG, strokewidth = 2.5)

# Team outline reads as the parent boundary above the tile hairlines.
for (x, y, w, h) in top_rects
    poly!(ax, Rect2f(x, y, w, h);
        color       = (:white, 0.0),
        strokecolor = INK_SOFT,
        strokewidth = 3.0,
    )
end

# Team label chips: a fixed elevated-bg backing keeps the header legible
# regardless of which tile tint sits underneath, only drawn where the parent
# rectangle is large enough to hold it.
for (i, (x, y, w, h)) in enumerate(top_rects)
    label  = "$(teams[i]) · $(round(Int, cat_totals[i])) TB"
    chip_w = min(w - 0.16, length(label) * 0.115 + 0.3)
    if w >= 1.6 && h >= 0.9 && chip_w > 0.6
        chip_h = 0.46
        chip_x = x + 0.08
        chip_y = y + h - 0.08 - chip_h
        poly!(ax, Rect2f(chip_x, chip_y, chip_w, chip_h);
            color       = ELEV_BG,
            strokecolor = INK_SOFT,
            strokewidth = 1.0,
        )
        text!(ax, chip_x + chip_w / 2, chip_y + chip_h / 2;
            text     = label,
            align    = (:center, :center),
            color    = INK,
            fontsize = 14,
            font     = :bold,
        )
    end
end

# Application labels: name + value, only when the tile is large enough to
# hold two lines of text without overflow (spec: smaller tiles omit labels).
for (i, (x, y, w, h)) in enumerate(leaf_rects)
    name  = leaf_names[i]
    label = "$(name)\n$(round(Int, leaf_values[i])) TB"
    if w >= max(0.9, length(name) * 0.075) && h >= 0.55
        text!(ax, x + w / 2, y + h / 2;
            text          = label,
            align         = (:center, :center),
            color         = contrast_ink(leaf_colors[i]),
            fontsize      = 12,
            justification = :center,
        )
    end
end

xlims!(ax, 0, TM_W)
ylims!(ax, 0, TM_H)

save("plot-$(THEME).png", fig; px_per_unit = 2)
