# anyplot.ai
# sankey-basic: Basic Sankey Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME        = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG       = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK           = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const ANYPLOT_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "Source"        # role: source
const TARGET = "Target"        # role: target
const VALUE = "Records sold (thousand)"  # role: value

# Data: invented sales of one record label by genre and sales channel, replace with your own table
df = DataFrame(
    SOURCE => ["Rock", "Rock", "Rock", "Rock", "Jazz", "Jazz", "Jazz", "Jazz",
               "Classical", "Classical", "Classical", "Classical", "Folk", "Folk", "Folk",
               "Electronic", "Electronic", "Electronic"],
    TARGET => ["Record shops", "Online shops", "Concerts", "Export",
               "Record shops", "Online shops", "Concerts", "Export",
               "Record shops", "Online shops", "Concerts", "Export",
               "Record shops", "Online shops", "Concerts",
               "Online shops", "Concerts", "Export"],
    VALUE => [38.0, 48.0, 30.0, 12.0, 22.0, 17.0, 26.0, 9.0, 28.0, 14.0, 19.0, 11.0,
              16.0, 12.0, 21.0, 44.0, 33.0, 24.0],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [SOURCE, TARGET, VALUE])
flows = [(r[SOURCE], r[TARGET], r[VALUE]) for r in eachrow(rows)]
sources = unique(rows[!, SOURCE])
targets = unique(rows[!, TARGET])

source_color = Dict(name => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, name) in enumerate(sources))

# --- Barycenter node ordering: minimizes ribbon crossings independently of the
# palette-assignment order above (which stays fixed so Coal keeps the brand green).
function barycenter_order(names, other_order, edges; as_source::Bool)
    rank = Dict(n => i for (i, n) in enumerate(other_order))
    return sort(names; by = name -> sum(rank[as_source ? t : s] * v for (s, t, v) in edges if (as_source ? s : t) == name) /
                                    sum(v for (s, t, v) in edges if (as_source ? s : t) == name))
end

source_order = barycenter_order(sources, targets, flows; as_source = true)
target_order = barycenter_order(targets, source_order, flows; as_source = false)
source_order = barycenter_order(sources, target_order, flows; as_source = true)

# --- Node column layout: stacked bars, gap proportional to total flow -------
gap = sum(v for (_, _, v) in flows) * 0.025

source_totals = [sum(v for (s, _, v) in flows if s == name) for name in source_order]
target_totals = [sum(v for (_, t, v) in flows if t == name) for name in target_order]

source_col_h = sum(source_totals) + gap * (length(source_order) - 1)
target_col_h = sum(target_totals) + gap * (length(target_order) - 1)
col_h = max(source_col_h, target_col_h)

source_offsets = cumsum(vcat(0.0, (source_totals .+ gap)[1:end-1]))
target_offsets = cumsum(vcat(0.0, (target_totals .+ gap)[1:end-1]))

source_top = (col_h - source_col_h) / 2 .+ (source_col_h .- source_offsets)
target_top = (col_h - target_col_h) / 2 .+ (target_col_h .- target_offsets)

source_pos = Dict(name => (top - h, top) for (name, top, h) in zip(source_order, source_top, source_totals))
target_pos = Dict(name => (top - h, top) for (name, top, h) in zip(target_order, target_top, target_totals))

# --- Per-node link segment allocation (stacked in the order of the other column)
source_seg = Dict{Tuple{String,String},Tuple{Float64,Float64}}()
for name in source_order
    outgoing = sort([(t, v) for (s, t, v) in flows if s == name],
                     by = pair -> findfirst(==(pair[1]), target_order))
    cur = source_pos[name][2]
    for (t, v) in outgoing
        source_seg[(name, t)] = (cur - v, cur)
        cur -= v
    end
end

target_seg = Dict{Tuple{String,String},Tuple{Float64,Float64}}()
for name in target_order
    incoming = sort([(s, v) for (s, t, v) in flows if t == name],
                     by = pair -> findfirst(==(pair[1]), source_order))
    cur = target_pos[name][2]
    for (s, v) in incoming
        target_seg[(s, name)] = (cur - v, cur)
        cur -= v
    end
end

# --- Figure -------------------------------------------------------------------
title_str = "sankey-basic · julia · makie · anyplot.ai"

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title           = title_str,
    titlesize       = 52,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
)

hidedecorations!(ax)
hidespines!(ax)

node_width = 0.35
x_right = 10.0
x0 = node_width
x1 = x_right - node_width
xm = (x0 + x1) / 2

xlims!(ax, -3.5, x_right + 3.5)
ylims!(ax, -col_h * 0.05, col_h * 1.05)

# --- Links: cubic-bezier ribbons, filled polygon between top/bottom curves --
tt = range(0.0, 1.0; length = 40)
for (s, t, v) in flows
    y0b, y0t = source_seg[(s, t)]
    y1b, y1t = target_seg[(s, t)]
    xc = @. (1 - tt)^3 * x0 + 3 * (1 - tt)^2 * tt * xm + 3 * (1 - tt) * tt^2 * xm + tt^3 * x1
    yc_top = @. (1 - tt)^3 * y0t + 3 * (1 - tt)^2 * tt * y0t + 3 * (1 - tt) * tt^2 * y1t + tt^3 * y1t
    yc_bot = @. (1 - tt)^3 * y0b + 3 * (1 - tt)^2 * tt * y0b + 3 * (1 - tt) * tt^2 * y1b + tt^3 * y1b
    ribbon = vcat(Point2f.(xc, yc_top), Point2f.(reverse(xc), reverse(yc_bot)))
    poly!(ax, ribbon; color = (source_color[s], 0.55), strokewidth = 0)
end

# --- Nodes: rectangles + direct labels ---------------------------------------
for name in source_order
    b, t = source_pos[name]
    rect = Point2f[(0.0, b), (node_width, b), (node_width, t), (0.0, t)]
    poly!(ax, rect; color = source_color[name], strokewidth = 1.5, strokecolor = PAGE_BG)
    text!(ax, -0.25, (b + t) / 2; text = "$name\n$(round(Int, t - b)) thousand records",
          align = (:right, :center), justification = :right, color = INK, fontsize = 22)
end

for name in target_order
    b, t = target_pos[name]
    rect = Point2f[(x_right - node_width, b), (x_right, b), (x_right, t), (x_right - node_width, t)]
    poly!(ax, rect; color = ANYPLOT_MUTED, strokewidth = 1.5, strokecolor = PAGE_BG)
    text!(ax, x_right + 0.25, (b + t) / 2; text = "$name\n$(round(Int, t - b)) thousand records",
          align = (:left, :center), justification = :left, color = INK, fontsize = 22)
end

# --- Save ---------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
