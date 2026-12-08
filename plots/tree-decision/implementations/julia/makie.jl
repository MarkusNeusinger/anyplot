# anyplot.ai
# tree-decision: Decision Tree Visualization with Probabilities
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-04

using CairoMakie
using Colors
using DataFrames
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Constants
const NODE_MARKER = Dict(:decision => :rect, :chance => :circle, :terminal => :rtriangle)
const NODE_COLOR  = Dict(:decision => IMPRINT_PALETTE[1], :chance => IMPRINT_PALETTE[2], :terminal => IMPRINT_PALETTE[3])
const X_STEP      = 3.5   # horizontal distance between tree levels
const LEAF_GAP    = 2.2   # vertical distance between neighbouring terminal nodes

# Columns: set these to your table's column names
const NODE_ID      = "Node ID"       # role: node_id
const NODE_TYPE    = "Node type"     # role: node_type
const PARENT_ID    = "Parent ID"     # role: parent_id
const BRANCH_LABEL = "Branch label"  # role: branch_label
const PROBABILITY  = "Probability"   # role: probability
const PAYOFF       = "Payoff (USD thousand)"  # role: payoff
const NODE_NAME    = "Node name"     # role: extra

# Data: replace this block with your own table, for example df = CSV.read("tree.csv", DataFrame)
# Software product-launch decision, two stages. Rows list parents before their
# children and keep the terminal nodes in top-to-bottom order.
df = DataFrame(
    NODE_ID      => ["D1", "T1", "C1", "T5", "D2", "T4", "C2", "T2", "T3"],
    NODE_TYPE    => ["decision", "terminal", "chance", "terminal", "decision", "terminal", "chance", "terminal", "terminal"],
    PARENT_ID    => [missing, "D1", "D1", "C1", "C1", "D2", "D2", "C2", "C2"],
    BRANCH_LABEL => [missing, "Abandon", "Launch Product", "Weak", "Strong", "Maintain", "Expand", "Low Comp", "High Comp"],
    PROBABILITY  => [missing, missing, missing, 0.45, 0.55, missing, missing, 0.65, 0.35],
    PAYOFF       => [missing, 0.0, missing, -200.0, missing, 750.0, missing, 1800.0, 400.0],
    NODE_NAME    => ["Launch?", "Abandon", "Market", "Weak", "Scale Up?", "Maintain", "Competition", "Low Comp", "High Comp"],
)

# Plot: reads only df and the constants above
n          = nrow(df)
index_of   = Dict(id => i for (i, id) in enumerate(df[!, NODE_ID]))
parent_idx = [get(index_of, coalesce(p, ""), 0) for p in df[!, PARENT_ID]]
children   = [findall(==(i), parent_idx) for i in 1:n]

# Node kind from the tree itself: no children is a terminal, children that carry
# probabilities make a chance node, anything else is a decision node
kind = [isempty(children[i]) ? :terminal :
        any(!ismissing, df[children[i], PROBABILITY]) ? :chance : :decision for i in 1:n]

# Tree layout: depth gives x, terminal nodes are spread evenly, parents sit at the mean of their children
depth = zeros(Int, n)
for i in 1:n
    parent_idx[i] > 0 && (depth[i] = depth[parent_idx[i]] + 1)
end
xs     = depth .* X_STEP
ys     = zeros(n)
leaves = findall(isempty, children)
ys[leaves] = (0:length(leaves)-1) .* LEAF_GAP
for i in n:-1:1
    isempty(children[i]) || (ys[i] = mean(ys[children[i]]))
end

# EMV rollback: chance nodes weigh their children, decision nodes take the best one
emv = zeros(n)
for i in n:-1:1
    kids = children[i]
    if isempty(kids)
        emv[i] = coalesce(df[i, PAYOFF], NaN)
    elseif kind[i] == :chance
        emv[i] = sum(coalesce(df[k, PROBABILITY], 0.0) * emv[k] for k in kids)
    else
        emv[i] = maximum(filter(!isnan, emv[kids]); init = NaN)
    end
end

# Pruned: every option of a decision node except the best one, with everything below it
pruned = falses(n)
for i in 1:n
    p = parent_idx[i]
    p == 0 && continue
    sibling_emv = [isnan(e) ? -Inf : e for e in emv[children[p]]]
    best = children[p][argmax(sibling_emv)]
    pruned[i] = pruned[p] || (kind[p] == :decision && i != best)
end

# Title — scale fontsize linearly when title exceeds 67-char baseline
title_str = "Product Launch Decision · tree-decision · julia · makie · anyplot.ai"
title_sz  = max(13, round(Int, 20 * min(1.0, 67.0 / length(title_str))))

# Figure — landscape 3200×1800 px (size 1600×900 × px_per_unit 2)
fig = Figure(
    size            = (1600, 900),
    fontsize        = 11,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    backgroundcolor    = PAGE_BG,
    title              = title_str,
    titlesize          = title_sz,
    titlecolor         = INK,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

xlims!(ax, minimum(xs) - 1.5, maximum(xs) + 1.5)
ylims!(ax, minimum(ys) - 1.5, maximum(ys) + 1.5)

# Draw edges (rendered before nodes so markers sit on top)
for i in 1:n
    p = parent_idx[i]
    p == 0 && continue
    x1, y1 = xs[p], ys[p]
    x2, y2 = xs[i], ys[i]
    is_pr  = pruned[i]
    dx     = x2 - x1
    dy     = y2 - y1
    elen   = sqrt(dx^2 + dy^2)

    ec  = is_pr ? RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.4f0) :
                  RGBAf(INK_SOFT.r,  INK_SOFT.g,  INK_SOFT.b,  0.9f0)
    lw  = is_pr ? 1.5 : 2.5
    lst = is_pr ? :dash : :solid

    lines!(ax, [x1, x2], [y1, y2]; color = ec, linewidth = lw, linestyle = lst)

    # Double-slash pruning marks (two perpendicular strokes across the edge)
    if is_pr
        nx_ = (-dy / elen) * 0.32
        ny_ = (dx  / elen) * 0.32
        pc  = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.8f0)
        for frac in (0.41, 0.51)
            ox = x1 + dx * frac
            oy = y1 + dy * frac
            lines!(ax, [ox - nx_, ox + nx_], [oy - ny_, oy + ny_];
                   color = pc, linewidth = 2.2)
        end
    end

    # Option name on decision branches, name plus probability on chance branches
    label = kind[p] == :chance && !ismissing(df[i, PROBABILITY]) ?
            "$(df[i, BRANCH_LABEL]) (p=$(round(df[i, PROBABILITY]; digits = 2)))" :
            string(coalesce(df[i, BRANCH_LABEL], ""))

    # Branch label offset perpendicular to edge; pruned edges use a larger offset
    # to stay clear of the double-slash marks
    off    = is_pr ? 0.8 : 0.5
    nx_off = (-dy / elen) * off
    ny_off = (dx  / elen) * off
    text!(ax, (x1 + x2) / 2 + nx_off, (y1 + y2) / 2 + ny_off;
          text = label, color = is_pr ? INK_MUTED : INK_SOFT, fontsize = 12, align = (:center, :center))
end

# Draw nodes
for i in 1:n
    ntype = kind[i]
    nc = pruned[i] ? RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.6f0) : NODE_COLOR[ntype]

    scatter!(ax, [xs[i]], [ys[i]];
             marker = NODE_MARKER[ntype], color = nc, markersize = 30,
             strokewidth = 1.5, strokecolor = PAGE_BG)

    lc = pruned[i] ? INK_MUTED : INK

    # Short node name above the marker
    text!(ax, xs[i], ys[i] + 0.62;
          text = string(coalesce(df[i, NODE_NAME], "")), color = lc, fontsize = 12, align = (:center, :bottom))

    # EMV (decision/chance) or payoff (terminal) below the marker
    value   = isnan(emv[i]) ? nothing : Int(round(emv[i]))
    money   = isnothing(value) ? "n/a" : value >= 0 ? "\$$(value)K" : "-\$$(abs(value))K"
    emv_str = ntype == :terminal ? money : "EMV=" * money
    text!(ax, xs[i], ys[i] - 0.62;
          text = emv_str, color = lc, fontsize = 12, align = (:center, :top))
end

# Legend in bottom strip
leg_elems = [
    MarkerElement(marker = NODE_MARKER[:decision], color = NODE_COLOR[:decision], strokewidth = 0, markersize = 14),
    MarkerElement(marker = NODE_MARKER[:chance],   color = NODE_COLOR[:chance],   strokewidth = 0, markersize = 14),
    MarkerElement(marker = NODE_MARKER[:terminal], color = NODE_COLOR[:terminal], strokewidth = 0, markersize = 14),
    LineElement(color = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.7f0), linewidth = 1.5, linestyle = :dash),
]
leg_labels = ["Decision node", "Chance node", "Terminal node", "Pruned branch"]

Legend(
    fig[2, 1],
    leg_elems,
    leg_labels;
    orientation  = :horizontal,
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 12,
    padding      = (10f0, 10f0, 4f0, 4f0),
)
rowsize!(fig.layout, 2, Fixed(28))

save("plot-$(THEME).png", fig; px_per_unit = 2)
