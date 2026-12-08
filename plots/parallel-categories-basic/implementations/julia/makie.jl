# anyplot.ai
# parallel-categories-basic: Basic Parallel Categories Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const CHANNEL = "Acquisition Channel"   # role: dimension_1
const PRODUCT = "Product Category"      # role: dimension_2
const OUTCOME = "Outcome"               # role: dimension_3
const SESSIONS = "Sessions"             # role: count

# Data: replace this block with your own table, for example df = CSV.read("journeys.csv", DataFrame)
df = DataFrame(
    CHANNEL => repeat(["Organic Search", "Paid Ads", "Referral"]; inner = 6),
    PRODUCT => repeat(["Electronics", "Electronics", "Apparel", "Apparel", "Home Decor", "Home Decor"], 3),
    OUTCOME => repeat(["Purchased", "Abandoned"], 9),
    SESSIONS => [
        58, 142, 46, 104, 39, 91,
        102, 78, 61, 89, 34, 96,
        151, 39, 88, 52, 63, 47,
    ],
)

# Plot: reads only df and the constants above
channels = unique(df[!, CHANNEL])
products = unique(df[!, PRODUCT])
outcomes = unique(df[!, OUTCOME])

# One row per combination: (channel_idx, product_idx, outcome_idx, count)
combos = [
    (
        findfirst(==(r[CHANNEL]), channels),
        findfirst(==(r[PRODUCT]), products),
        findfirst(==(r[OUTCOME]), outcomes),
        r[SESSIONS],
    ) for r in eachrow(df)
]

channel_totals = [sum(c[4] for c in combos if c[1] == i) for i in eachindex(channels)]
product_totals = [sum(c[4] for c in combos if c[2] == i) for i in eachindex(products)]
outcome_totals = [sum(c[4] for c in combos if c[3] == i) for i in eachindex(outcomes)]

# Vertical layout is in session counts, so spacing scales with the data
grand_total = sum(df[!, SESSIONS])
gap = grand_total * 0.029
label_lift = grand_total * 0.013
header_lift = grand_total * 0.05

# Top edge of each category's node, stacked top-to-bottom and centered on zero
function node_tops(totals)
    total_height = sum(totals) + gap * (length(totals) - 1)
    tops = Float64[]
    y = total_height / 2
    for cnt in totals
        push!(tops, y)
        y -= cnt + gap
    end
    return tops
end

channel_tops = node_tops(channel_totals)
product_tops = node_tops(product_totals)
outcome_tops = node_tops(outcome_totals)

# Stacks the combos touching a node top-to-bottom by `order_key`, so each
# node edge can use an order tailored to the ribbons it feeds. A node's
# rectangle is solid, so its incoming edge and outgoing edge are free to use
# independent stacking orders, which keeps same-outcome ribbons contiguous.
function stack_positions(n_categories, dim_idx, tops, order_key)
    offsets = Dict{NTuple{3,Int},Tuple{Float64,Float64}}()
    for ci in 1:n_categories
        cat_combos = sort(filter(c -> c[dim_idx] == ci, combos); by = order_key)
        current_top = tops[ci]
        for c in cat_combos
            y_bottom = current_top - c[4]
            offsets[(c[1], c[2], c[3])] = (current_top, y_bottom)
            current_top = y_bottom
        end
    end
    return offsets
end

channel_pos = stack_positions(length(channels), 1, channel_tops, c -> (c[2], c[3]))
product_pos_in = stack_positions(length(products), 2, product_tops, c -> (c[1], c[3]))
product_pos_out = stack_positions(length(products), 2, product_tops, c -> (c[3], c[1]))
outcome_pos = stack_positions(length(outcomes), 3, outcome_tops, c -> (c[2], c[1]))

smoothstep(t) = t * t * (3 - 2t)

# Three axes, left to right
const X_AXES = [0.0, 1.6, 3.2]
const NODE_HW = 0.09
const N_SAMPLES = 40

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "parallel-categories-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    xgridvisible = false,
    ygridvisible = false,
)
hidespines!(ax)
hidexdecorations!(ax)
hideydecorations!(ax)
xlims!(ax, X_AXES[1] - 1.6, X_AXES[3] + 1.6)

# Ribbons: smooth bands colored by the source dimension. Widest first so the
# thinner ribbons layered on top stay readable.
ribbon_edges = [
    (channel_pos, product_pos_in, X_AXES[1], X_AXES[2]),
    (product_pos_out, outcome_pos, X_AXES[2], X_AXES[3]),
]
for c in sort(combos; by = x -> -x[4])
    key = (c[1], c[2], c[3])
    color = IMPRINT_PALETTE[mod1(c[1], length(IMPRINT_PALETTE))]
    for (pos_l, pos_r, x_from, x_to) in ribbon_edges
        x_left, x_right = x_from + NODE_HW, x_to - NODE_HW
        yt_l, yb_l = pos_l[key]
        yt_r, yb_r = pos_r[key]
        xs = range(x_left, x_right; length = N_SAMPLES)
        t = smoothstep.((xs .- x_left) ./ (x_right - x_left))
        band!(
            ax, xs, yb_l .+ (yb_r - yb_l) .* t, yt_l .+ (yt_r - yt_l) .* t;
            color = RGBAf(color.r, color.g, color.b, 0.45),
        )
    end
end

# Nodes: one rectangle per category, labeled with name and total count
dimensions = [
    (channels, channel_totals, channel_tops, :left),
    (products, product_totals, product_tops, :top),
    (outcomes, outcome_totals, outcome_tops, :right),
]
for (d, (names, totals, tops, side)) in enumerate(dimensions), (i, name) in enumerate(names)
    x = X_AXES[d]
    y_top = tops[i]
    y_bottom = y_top - totals[i]
    poly!(
        ax,
        Point2f[
            (x - NODE_HW, y_bottom), (x + NODE_HW, y_bottom),
            (x + NODE_HW, y_top), (x - NODE_HW, y_top),
        ];
        color = d == 1 ? IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] : ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1,
    )
    label = "$(name) ($(totals[i]))"
    if side == :left
        text!(ax, x - NODE_HW - 0.04, (y_top + y_bottom) / 2; text = label,
            align = (:right, :center), color = INK, fontsize = 14)
    elseif side == :right
        text!(ax, x + NODE_HW + 0.04, (y_top + y_bottom) / 2; text = label,
            align = (:left, :center), color = INK, fontsize = 14)
    else
        text!(ax, x, y_top + label_lift; text = label,
            align = (:center, :bottom), color = INK, fontsize = 14)
    end
end

# Dimension headers
header_y = maximum([channel_tops[1], product_tops[1], outcome_tops[1]]) + header_lift
for (x, header) in zip(X_AXES, [CHANNEL, PRODUCT, OUTCOME])
    text!(ax, x, header_y; text = header, align = (:center, :bottom), color = INK, fontsize = 16)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
