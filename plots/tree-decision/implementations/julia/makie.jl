# anyplot.ai
# tree-decision: Decision Tree Visualization with Probabilities
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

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

const COL_DECISION = IMPRINT_PALETTE[1]  # brand green — decision nodes
const COL_CHANCE   = IMPRINT_PALETTE[2]  # lavender    — chance nodes
const COL_TERMINAL = IMPRINT_PALETTE[3]  # blue        — terminal nodes

# Constants
const FONT_SZ     = 15     # every node name, value, branch label and legend entry
const MARKER_SZ   = 30     # node marker size in px
const LABEL_GAP   = 8      # px between a marker's edge and its text
const COL_STEP    = 3.0    # horizontal distance between depth columns
const LABEL_FRAC  = 0.45   # position of a branch label along its edge
const STRIKE_FRAC = (0.72, 0.80)  # positions of the double strike on a pruned edge

# Columns: set these to your table's column names
const NODE_ID      = "node_id"        # role: node_id
const NODE_TYPE    = "node_type"      # role: node_type
const PARENT_ID    = "parent_id"      # role: parent_id
const BRANCH_LABEL = "branch_label"   # role: branch_label
const PROBABILITY  = "probability"    # role: probability
const PAYOFF       = "payoff"         # role: payoff
const EMV          = "emv"            # role: emv
const PRUNED       = "pruned"         # role: pruned
const NODE_NAME    = "node_name"      # role: extra

# Data: software company product-launch decision tree; replace this block with your own table
# Rows run top to bottom through the tree: a node's first child is drawn above its later siblings
# Stage 1: Launch (D1) vs Abandon (T1)
# Stage 2 (after strong market): Expand (D2→C2) vs Maintain (T4)
# Rollback:
#   EMV(C2)  = 0.65×1800 + 0.35×400  = 1310
#   EMV(D2)  = max(1310, 750) = 1310  → Expand wins, Maintain pruned
#   EMV(C1)  = 0.55×1310 + 0.45×(−200) = 631
#   EMV(D1)  = max(631, 0) = 631      → Launch wins, Abandon pruned
df = DataFrame(
    NODE_ID      => ["D1", "C1", "D2", "C2", "T2", "T3", "T4", "T5", "T1"],
    NODE_TYPE    => ["decision", "chance", "decision", "chance", "terminal", "terminal", "terminal", "terminal", "terminal"],
    PARENT_ID    => ["", "D1", "C1", "D2", "C2", "C2", "D2", "C1", "D1"],
    BRANCH_LABEL => ["", "Launch Product", "Strong", "Expand", "Low Comp", "High Comp", "Maintain", "Weak", "Abandon"],
    PROBABILITY  => [NaN, NaN, 0.55, NaN, 0.65, 0.35, NaN, 0.45, NaN],
    PAYOFF       => [NaN, NaN, NaN, NaN, 1800.0, 400.0, 750.0, -200.0, 0.0],
    EMV          => [631.0, 631.0, 1310.0, 1310.0, NaN, NaN, NaN, NaN, NaN],
    PRUNED       => [false, false, false, false, false, false, true, false, true],
    NODE_NAME    => ["Launch?", "Market", "Scale Up?", "Competition", "Low Comp", "High Comp", "Maintain", "Weak", "Abandon"],
)

# Plot: reads only df and the constants above
node_ids   = df[!, NODE_ID]
node_types = Symbol.(df[!, NODE_TYPE])
parents    = [ismissing(p) ? "" : p for p in df[!, PARENT_ID]]
node_pr    = coalesce.(df[!, PRUNED], false)
payoffs    = Float64.(coalesce.(df[!, PAYOFF], NaN))
emvs       = Float64.(coalesce.(df[!, EMV], NaN))
probs      = Float64.(coalesce.(df[!, PROBABILITY], NaN))
row_of     = Dict(node_ids[i] => i for i in eachindex(node_ids))
type_of    = Dict(node_ids[i] => node_types[i] for i in eachindex(node_ids))

# Layout from the parent column: depth sets the column, every terminal gets a row of its own
# (first row at the top, equal spacing), a parent sits at the mean row of its children
depth = zeros(Int, length(node_ids))
for i in eachindex(node_ids)
    haskey(row_of, parents[i]) && (depth[i] = depth[row_of[parents[i]]] + 1)
end
kids = Dict(id => [j for j in eachindex(node_ids) if parents[j] == id] for id in node_ids)
leaves = [i for i in eachindex(node_ids) if isempty(kids[node_ids[i]])]
node_ys = zeros(length(node_ids))
for (k, i) in enumerate(leaves)
    node_ys[i] = length(leaves) - k + 1
end
for i in reverse(eachindex(node_ids))
    isempty(kids[node_ids[i]]) || (node_ys[i] = sum(node_ys[kids[node_ids[i]]]) / length(kids[node_ids[i]]))
end
node_xs    = depth .* COL_STEP
pos_lookup = Dict(node_ids[i] => (node_xs[i], node_ys[i]) for i in eachindex(node_ids))

# One edge per row that has a parent; chance branches carry their probability
edge_rows   = [i for i in eachindex(node_ids) if haskey(row_of, parents[i])]
edge_froms  = [parents[i] for i in edge_rows]
edge_tos    = [node_ids[i] for i in edge_rows]
edge_pruned = [node_pr[i] for i in edge_rows]
edge_labels = [
    type_of[parents[i]] == :chance ?
        "$(df[i, BRANCH_LABEL]) (p=$(round(probs[i]; digits = 2)))" :
        df[i, BRANCH_LABEL]
    for i in edge_rows
]

# Title — scale fontsize linearly when title exceeds 67-char baseline
title_str = "Product Launch Decision · tree-decision · julia · makie · anyplot.ai"
n_chars   = length(title_str)
title_sz  = max(13, round(Int, 20 * min(1.0, 67.0 / n_chars)))

# Figure — landscape 3200×1800 px (size 1600×900 × px_per_unit 2)
fig = Figure(
    size            = (1600, 900),
    fontsize        = FONT_SZ,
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

xlims!(ax, minimum(node_xs) - 0.8, maximum(node_xs) + 1.1)
ylims!(ax, minimum(node_ys) - 0.75, maximum(node_ys) + 0.75)

# Draw edges (rendered before nodes so markers sit on top)
for i in eachindex(edge_froms)
    x1, y1 = pos_lookup[edge_froms[i]]
    x2, y2 = pos_lookup[edge_tos[i]]
    is_pr  = edge_pruned[i]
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
        nx_ = (-dy / elen) * 0.2
        ny_ = (dx  / elen) * 0.2
        pc  = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.8f0)
        for frac in STRIKE_FRAC
            ox = x1 + dx * frac
            oy = y1 + dy * frac
            lines!(ax, [ox - nx_, ox + nx_], [oy - ny_, oy + ny_];
                   color = pc, linewidth = 2.2)
        end
    end

    # Branch label on the clear side of its edge: below-right of a rising edge, above-right of a falling one
    lc     = is_pr ? INK_MUTED : INK_SOFT
    rising = dy > 0
    text!(ax, x1 + dx * LABEL_FRAC, y1 + dy * LABEL_FRAC;
          text = edge_labels[i], color = lc, fontsize = FONT_SZ,
          align = (:left, rising ? :top : :bottom),
          offset = (LABEL_GAP, rising ? -LABEL_GAP : LABEL_GAP))
end

# Draw nodes
half_sz = MARKER_SZ / 2
for i in eachindex(node_ids)
    x      = node_xs[i]
    y      = node_ys[i]
    ntype  = node_types[i]
    pruned = node_pr[i]
    name   = string(coalesce(df[i, NODE_NAME], ""))

    nc = if pruned
        RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.6f0)
    elseif ntype == :decision
        COL_DECISION
    elseif ntype == :chance
        COL_CHANCE
    else
        COL_TERMINAL
    end

    mk = ntype == :decision  ? :rect :
         ntype == :chance    ? :circle :
                               :rtriangle

    scatter!(ax, [x], [y];
             marker = mk, color = nc, markersize = MARKER_SZ,
             strokewidth = 1.5, strokecolor = PAGE_BG)

    lc = pruned ? INK_MUTED : INK

    # Short node name directly above the marker
    text!(ax, x, y; text = name, color = lc, fontsize = FONT_SZ,
          align = (:center, :bottom), offset = (0, half_sz + LABEL_GAP))

    # Payoff directly right of a terminal triangle, EMV directly below a decision/chance node
    value  = ntype == :terminal ? payoffs[i] : emvs[i]
    sign   = value < 0 ? "-" : ""
    amount = isfinite(value) ? "$(sign)\$$(abs(Int(round(value))))K" : "n/a"
    if ntype == :terminal
        text!(ax, x, y; text = amount, color = lc, fontsize = FONT_SZ,
              align = (:left, :center), offset = (half_sz + LABEL_GAP, 0))
    else
        text!(ax, x, y; text = "EMV=$(amount)", color = lc, fontsize = FONT_SZ,
              align = (:center, :top), offset = (0, -(half_sz + LABEL_GAP)))
    end
end

# Legend in bottom strip
leg_elems = [
    MarkerElement(marker = :rect,      color = COL_DECISION, strokewidth = 0, markersize = 14),
    MarkerElement(marker = :circle,    color = COL_CHANCE,   strokewidth = 0, markersize = 14),
    MarkerElement(marker = :rtriangle, color = COL_TERMINAL, strokewidth = 0, markersize = 14),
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
    labelsize    = FONT_SZ,
    padding      = (10f0, 10f0, 4f0, 4f0),
)
rowsize!(fig.layout, 2, Fixed(32))

save("plot-$(THEME).png", fig; px_per_unit = 2)
