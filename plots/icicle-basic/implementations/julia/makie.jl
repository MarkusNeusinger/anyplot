# anyplot.ai
# icicle-basic: Basic Icicle Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames

# Theme tokens -----------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"

# Imprint palette: all eight positions, one per top-level branch in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Root band and the "other" leaf strip are data-bearing fills (they encode a
# value, not chrome), so -- unlike the usual theme-adaptive neutral/muted
# anchors -- they stay a single fixed hex in both renders.
const FIXED_NEUTRAL = colorant"#726F64"
const FIXED_MUTED   = colorant"#B0AA98"

# Columns: set these to your table's column names
const NAME   = "Name"         # role: name
const PARENT = "Parent"       # role: parent
const VALUE  = "Size (KB)"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("tree.csv", DataFrame)
# Source-tree file sizes (KB) for a small web app repository. Folders carry 0;
# their size is the sum of their contents, computed below the block.
df = DataFrame(
    NAME => [
        "project", "src", "components", "Button.jsx", "Modal.jsx", "Table.jsx",
        "utils", "format.js", "validate.js", "hooks", "useAuth.js", "styles", "theme.css",
        "docs", "guides", "setup.md", "deploy.md", "api", "reference.md",
        "tests", "unit", "button.test.js", "utils.test.js", "integration", "flow.test.js",
        "assets", "images", "logo.png", "banner.png", "fonts", "inter.woff2", "config.json",
    ],
    PARENT => [
        "", "project", "src", "components", "components", "components",
        "src", "utils", "utils", "src", "hooks", "src", "styles",
        "project", "docs", "guides", "guides", "docs", "api",
        "project", "tests", "unit", "unit", "tests", "integration",
        "project", "assets", "images", "images", "assets", "fonts", "project",
    ],
    VALUE => [
        0.0, 0.0, 0.0, 12.0, 18.0, 25.0,
        0.0, 8.0, 10.0, 0.0, 14.0, 0.0, 6.0,
        0.0, 0.0, 15.0, 20.0, 0.0, 30.0,
        0.0, 0.0, 9.0, 7.0, 0.0, 22.0,
        0.0, 0.0, 45.0, 60.0, 0.0, 35.0, 5.0,
    ],
)

# Plot -----------------------------------------------------------------------
children  = Dict{String,Vector{String}}()
raw_value = Dict{String,Float64}()
root      = ""
known     = Set(String.(skipmissing(df[!, NAME])))
for row in eachrow(df)
    ismissing(row[NAME]) && continue
    raw_value[row[NAME]] = coalesce(row[VALUE], 0.0)
    # the root is the node whose parent is empty, missing or not a node
    if ismissing(row[PARENT]) || !(row[PARENT] in known)
        isempty(root) && global root = row[NAME]
    else
        push!(get!(children, row[PARENT], String[]), row[NAME])
    end
end

# Icicle layout helpers -- recursive tree partition (data-layout only).
function subtree_value(name, children, raw_value)
    kids = get(children, name, String[])
    isempty(kids) ? raw_value[name] : sum(subtree_value(k, children, raw_value) for k in kids)
end

function leaf_levels!(acc, name, level, children)
    kids = get(children, name, String[])
    if isempty(kids)
        push!(acc, level)
    else
        for k in kids
            leaf_levels!(acc, k, level + 1, children)
        end
    end
end

# Leaves with no children stretch down to the bottom row (no children to
# fill the space below them) -- the classic icicle-chart visual convention.
# `branch` is threaded down from the root's direct children so each rect
# already knows which top-level folder it belongs to.
function layout_icicle!(rects, name, x0, x1, level, max_depth, children, raw_value, branch)
    kids = get(children, name, String[])
    row_span = isempty(kids) ? (max_depth - level + 1) : 1
    push!(rects, (name = name, x0 = x0, x1 = x1, level = level, row_span = row_span, branch = branch))
    if !isempty(kids)
        total = subtree_value(name, children, raw_value)
        cx = x0
        for k in kids
            w = subtree_value(k, children, raw_value) / total * (x1 - x0)
            child_branch = level == 0 ? k : branch
            layout_icicle!(rects, k, cx, cx + w, level + 1, max_depth, children, raw_value, child_branch)
            cx += w
        end
    end
end

# Depth-within-branch tint via perceptually uniform LCHab lightness lift
# toward a fixed ceiling (never the theme background), so a given depth
# renders the identical color in both light and dark PNGs -- only the
# surrounding chrome is allowed to flip.
function tint_lightness(base::RGB, frac::Float64)
    lch      = convert(LCHab, base)
    target_l = min(lch.l + 28.0, 90.0)
    l        = lch.l + frac * (target_l - lch.l)
    convert(RGB, LCHab(l, lch.c, lch.h))
end

leaf_lvls = Int[]
leaf_levels!(leaf_lvls, root, 0, children)
max_depth = maximum(leaf_lvls)
total_kb  = subtree_value(root, children, raw_value)

rects = NamedTuple[]
layout_icicle!(rects, root, 0.0, total_kb, 0, max_depth, children, raw_value, "")

# Branch color: each top-level folder owns a palette position; a root-level
# file (no folder of its own) reads as "other" via the muted anchor. Deeper
# nodes within a branch lighten toward a shared ceiling so depth reads as a
# lightness ramp without spending extra hues.
top_level    = children[root]
folders      = [k for k in top_level if haskey(children, k)]
branch_color = Dict{String,RGB}(k => IMPRINT_PALETTE[i] for (i, k) in enumerate(folders))
for k in top_level
    haskey(branch_color, k) || (branch_color[k] = FIXED_MUTED)
end

rect_colors = Vector{RGB}(undef, length(rects))
for (i, r) in enumerate(rects)
    if r.name == root
        rect_colors[i] = FIXED_NEUTRAL
    else
        base = branch_color[r.branch]
        frac = max_depth > 1 ? (r.level - 1) / (max_depth - 1) : 0.0
        rect_colors[i] = tint_lightness(base, frac)
    end
end

# Title scaled to fit if it ever runs past the mandated-title baseline.
title_text    = "icicle-basic · julia · makie · anyplot.ai"
title_default = 20
title_size = length(title_text) > 67 ?
    max(round(Int, title_default * 67 / length(title_text)), 14) :
    title_default

fig = Figure(size = (1600, 900), backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title           = title_text,
    titlesize       = title_size,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

rows = max_depth + 1  # total row bands, root at the top, deepest leaves at the bottom
for (i, r) in enumerate(rects)
    y0 = rows - (r.level + r.row_span)
    y1 = rows - r.level
    poly!(ax, Rect2f(r.x0, y0, r.x1 - r.x0, y1 - y0);
        color       = rect_colors[i],
        strokecolor = PAGE_BG,
        strokewidth = 2.5,
    )
end

# Labels: name + size, only where the tile is wide enough to hold the text
# without overflowing (spec: hide labels on small nodes). The root band
# spans the full width and always fits.
for (i, r) in enumerate(rects)
    w      = r.x1 - r.x0
    val    = subtree_value(r.name, children, raw_value)
    label  = r.name == root ?
        "$(r.name) · $(round(Int, val)) KB total" :
        "$(r.name)\n$(round(Int, val)) KB"
    maxlen = maximum(length, split(label, '\n'))
    if w >= max(0.032 * total_kb, 0.0055 * total_kb * maxlen)
        y0 = rows - (r.level + r.row_span)
        y1 = rows - r.level
        c  = rect_colors[i]
        text!(ax, r.x0 + w / 2, (y0 + y1) / 2;
            text          = label,
            align         = (:center, :center),
            justification = :center,
            color         = 0.2126 * red(c) + 0.7152 * green(c) + 0.0722 * blue(c) > 0.5 ?
                colorant"#1A1A17" : colorant"#FAF8F1",
            fontsize      = 13,
            font          = r.name == root ? :bold : :regular,
        )
    end
end

xlims!(ax, 0, total_kb)
ylims!(ax, 0, rows)

save("plot-$(THEME).png", fig; px_per_unit = 2)
