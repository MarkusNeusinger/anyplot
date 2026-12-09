# anyplot.ai
# tree-decision: Decision Tree Visualization with Probabilities
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-04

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
const LAYOUT_X     = "layout_x"       # role: extra
const LAYOUT_Y     = "layout_y"       # role: extra

# Data: software company product-launch decision tree; replace this block with your own table
# Stage 1: Launch (D1) vs Abandon (T1)
# Stage 2 (after strong market): Expand (D2→C2) vs Maintain (T4)
# Rollback:
#   EMV(C2)  = 0.65×1800 + 0.35×400  = 1310
#   EMV(D2)  = max(1310, 750) = 1310  → Expand wins, Maintain pruned
#   EMV(C1)  = 0.55×1310 + 0.45×(−200) = 631
#   EMV(D1)  = max(631, 0) = 631      → Launch wins, Abandon pruned
df = DataFrame(
    NODE_ID      => ["D1", "T1", "C1", "T5", "D2", "T4", "C2", "T2", "T3"],
    NODE_TYPE    => ["decision", "terminal", "chance", "terminal", "decision", "terminal", "chance", "terminal", "terminal"],
    PARENT_ID    => ["", "D1", "D1", "C1", "C1", "D2", "D2", "C2", "C2"],
    BRANCH_LABEL => ["", "Abandon", "Launch Product", "Weak", "Strong", "Maintain", "Expand", "Low Comp", "High Comp"],
    PROBABILITY  => [NaN, NaN, NaN, 0.45, 0.55, NaN, NaN, 0.65, 0.35],
    PAYOFF       => [NaN, 0.0, NaN, -200.0, NaN, 750.0, NaN, 1800.0, 400.0],
    EMV          => [631.0, NaN, 631.0, NaN, 1310.0, NaN, 1310.0, NaN, NaN],
    PRUNED       => [false, true, false, false, false, true, false, false, false],
    NODE_NAME    => ["Launch?", "Abandon", "Market", "Weak", "Scale Up?", "Maintain", "Competition", "Low Comp", "High Comp"],
    LAYOUT_X     => [0.0, 3.0, 3.0, 6.5, 6.5, 10.0, 10.0, 13.5, 13.5],
    LAYOUT_Y     => [1.5, -1.5, 4.5, 2.5, 6.0, 4.0, 8.0, 9.0, 7.0],
)

# Plot: reads only df and the constants above
node_ids   = df[!, NODE_ID]
node_types = Symbol.(df[!, NODE_TYPE])
node_xs    = Float64.(coalesce.(df[!, LAYOUT_X], NaN))
node_ys    = Float64.(coalesce.(df[!, LAYOUT_Y], NaN))
node_pr    = coalesce.(df[!, PRUNED], false)
payoffs    = Float64.(coalesce.(df[!, PAYOFF], NaN))
emvs       = Float64.(coalesce.(df[!, EMV], NaN))
probs      = Float64.(coalesce.(df[!, PROBABILITY], NaN))
pos_lookup = Dict(node_ids[i] => (node_xs[i], node_ys[i]) for i in eachindex(node_ids))
type_of    = Dict(node_ids[i] => node_types[i] for i in eachindex(node_ids))

# One edge per row that has a parent; chance branches carry their probability
edge_rows   = [i for i in eachindex(node_ids) if !ismissing(df[i, PARENT_ID]) && haskey(pos_lookup, df[i, PARENT_ID])]
edge_froms  = [df[i, PARENT_ID] for i in edge_rows]
edge_tos    = [node_ids[i] for i in edge_rows]
edge_pruned = [node_pr[i] for i in edge_rows]
edge_labels = [
    type_of[df[i, PARENT_ID]] == :chance ?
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

xs_ok = filter(isfinite, node_xs)
ys_ok = filter(isfinite, node_ys)
xlims!(ax, minimum(xs_ok) - 1.5, maximum(xs_ok) + 2.0)
ylims!(ax, minimum(ys_ok) - 1.5, maximum(ys_ok) + 1.5)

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

    # Branch label offset perpendicular to edge (counter-clockwise normal)
    # Pruned-edge labels use a larger offset to avoid collision with double-slash marks
    mx     = (x1 + x2) / 2
    my     = (y1 + y2) / 2
    off    = is_pr ? 0.8 : 0.5
    nx_off = (-dy / elen) * off
    ny_off = (dx  / elen) * off
    lc     = is_pr ? INK_MUTED : INK_SOFT
    text!(ax, mx + nx_off, my + ny_off;
          text = edge_labels[i], color = lc, fontsize = 12, align = (:center, :center))
end

# Draw nodes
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
             marker = mk, color = nc, markersize = 30,
             strokewidth = 1.5, strokecolor = PAGE_BG)

    lc = pruned ? INK_MUTED : INK

    # Short node name above the marker
    text!(ax, x, y + 0.62;
          text = name, color = lc, fontsize = 12, align = (:center, :bottom))

    # EMV (decision/chance) or payoff (terminal) below the marker
    value   = ntype == :terminal ? payoffs[i] : emvs[i]
    sign    = value < 0 ? "-" : ""
    amount  = isfinite(value) ? "$(sign)\$$(abs(Int(round(value))))K" : "n/a"
    emv_str = ntype == :terminal ? amount : "EMV=$(amount)"
    text!(ax, x, y - 0.62;
          text = emv_str, color = lc, fontsize = 12, align = (:center, :top))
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
    labelsize    = 12,
    padding      = (10f0, 10f0, 4f0, 4f0),
)
rowsize!(fig.layout, 2, Fixed(28))

save("plot-$(THEME).png", fig; px_per_unit = 2)
