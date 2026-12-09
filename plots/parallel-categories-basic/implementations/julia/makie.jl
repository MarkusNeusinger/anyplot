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
const CHANNEL = "Acquisition Channel"   # role: dimension_
const PRODUCT = "Product Category"      # role: dimension_
const OUTCOME = "Outcome"               # role: dimension_
const SESSIONS = "Sessions"             # role: count

# Data: replace this block with your own table, for example df = CSV.read("journeys.csv", DataFrame)
df = DataFrame(
    CHANNEL => repeat(["Organic Search", "Paid Ads", "Referral"]; inner = 6),
    PRODUCT => repeat(["Electronics", "Apparel", "Home Decor"]; inner = 2, outer = 3),
    OUTCOME => repeat(["Purchased", "Abandoned"]; outer = 9),
    SESSIONS => [58, 142, 46, 104, 39, 91,
                 102, 78, 61, 89, 34, 96,
                 151, 39, 88, 52, 63, 47],
)

# Plot: reads only df and the constants above
dims = [CHANNEL, PRODUCT, OUTCOME]
cats = [unique(df[!, d]) for d in dims]
idx = [[findfirst(==(v), cats[k]) for v in df[!, dims[k]]] for k in 1:3]
counts = df[!, SESSIONS]
totals = [[sum(counts[idx[k] .== i]) for i in eachindex(cats[k])] for k in 1:3]

# Stack each dimension's categories top-to-bottom, centered on zero
gap = sum(totals[1]) * 0.07
tops = map(totals) do t
    h = sum(t) + gap * (length(t) - 1)
    h / 2 .- (cumsum(t) .- t) .- gap .* (0:length(t)-1)
end

# Stack the rows touching a node top-to-bottom by `order_key`; the incoming and
# outgoing edge of a node can use different orders, which keeps ribbons headed
# for the same category contiguous and so reduces crossings.
function stack_positions(k, order_key)
    pos = zeros(nrow(df), 2)
    for i in eachindex(cats[k])
        rows = sort(findall(==(i), idx[k]); by = order_key)
        y = tops[k][i]
        for r in rows
            pos[r, :] = [y, y - counts[r]]
            y -= counts[r]
        end
    end
    return pos
end

pos_first = stack_positions(1, r -> (idx[2][r], idx[3][r]))
pos_prod_in = stack_positions(2, r -> (idx[1][r], idx[3][r]))
pos_prod_out = stack_positions(2, r -> (idx[3][r], idx[1][r]))
pos_last = stack_positions(3, r -> (idx[2][r], idx[1][r]))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
xs_axis = [0.0, 1.6, 3.2]
node_hw = 0.25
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
xlims!(ax, xs_axis[1] - 1.6, xs_axis[3] + 1.6)

# Ribbons colored by the first dimension, widest first so thin ones stay visible
smoothstep(t) = t * t * (3 - 2t)
edges = [(1, pos_first, pos_prod_in), (2, pos_prod_out, pos_last)]
for r in sortperm(counts; rev = true), (k, from, to) in edges
    xa, xb = xs_axis[k] + node_hw, xs_axis[k+1] - node_hw
    xs = range(xa, xb; length = 40)
    t = smoothstep.((xs .- xa) ./ (xb - xa))
    ytop = from[r, 1] .+ (to[r, 1] - from[r, 1]) .* t
    ybot = from[r, 2] .+ (to[r, 2] - from[r, 2]) .* t
    c = IMPRINT_PALETTE[mod1(idx[1][r], length(IMPRINT_PALETTE))]
    band!(ax, xs, ybot, ytop; color = RGBAf(c.r, c.g, c.b, 0.45))
end

# Nodes: one rectangle per category, labeled with name and total
for k in 1:3, i in eachindex(cats[k])
    x, ytop = xs_axis[k], tops[k][i]
    ybot = ytop - totals[k][i]
    poly!(
        ax,
        Point2f[(x - node_hw, ybot), (x + node_hw, ybot), (x + node_hw, ytop), (x - node_hw, ytop)];
        color = k == 1 ? IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] : ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1,
    )
    label = "$(cats[k][i]) ($(totals[k][i]))"
    if k == 2
        text!(ax, x, (ytop + ybot) / 2; text = "$(cats[k][i])\n$(totals[k][i])", align = (:center, :center),
            justification = :center, color = INK, fontsize = 14)
    else
        text!(ax, x + (k == 1 ? -1 : 1) * (node_hw + 0.04), (ytop + ybot) / 2; text = label,
            align = (k == 1 ? :right : :left, :center), color = INK, fontsize = 14)
    end
end

# Dimension headers
header_y = maximum(t[1] for t in tops) + gap * 1.1
for k in 1:3
    text!(ax, xs_axis[k], header_y; text = dims[k], align = (:center, :bottom), color = INK, fontsize = 16)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
