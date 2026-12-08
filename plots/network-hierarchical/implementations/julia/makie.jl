# anyplot.ai
# network-hierarchical: Hierarchical Network Graph with Tree Layout
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Statistics

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one position per organizational level (level 0 = root)
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const NODE   = "Employee ID"   # role: node
const PARENT = "Reports to"    # role: parent
const LABEL  = "Job title"     # role: label
const LEVEL  = "Level"         # role: level
const BAND   = "Level name"    # role: extra

# Data: replace this block with your own table, for example df = CSV.read("org.csv", DataFrame)
rows = [
    ("ceo", "", "CEO", 0, "CEO"),
    ("vp_eng", "ceo", "VP Engineering", 1, "VP"),
    ("vp_sales", "ceo", "VP Sales", 1, "VP"),
    ("vp_ops", "ceo", "VP Operations", 1, "VP"),
    ("dir_fe", "vp_eng", "Dir. Frontend", 2, "Director"),
    ("dir_be", "vp_eng", "Dir. Backend", 2, "Director"),
    ("dir_qa", "vp_eng", "Dir. QA", 2, "Director"),
    ("dir_ent", "vp_sales", "Dir. Enterprise", 2, "Director"),
    ("dir_smb", "vp_sales", "Dir. SMB", 2, "Director"),
    ("dir_hr", "vp_ops", "Dir. HR", 2, "Director"),
    ("dir_fin", "vp_ops", "Dir. Finance", 2, "Director"),
    ("dir_log", "vp_ops", "Dir. Logistics", 2, "Director"),
    ("mgr_fe_a", "dir_fe", "Eng Mgr A", 3, "Manager / IC"),
    ("mgr_fe_b", "dir_fe", "Eng Mgr B", 3, "Manager / IC"),
    ("mgr_be_a", "dir_be", "Eng Mgr C", 3, "Manager / IC"),
    ("mgr_be_b", "dir_be", "Eng Mgr D", 3, "Manager / IC"),
    ("lead_qa", "dir_qa", "QA Lead", 3, "Manager / IC"),
    ("mgr_sales_a", "dir_ent", "Sales Mgr A", 3, "Manager / IC"),
    ("mgr_sales_b", "dir_ent", "Sales Mgr B", 3, "Manager / IC"),
    ("mgr_sales_c", "dir_smb", "Sales Mgr C", 3, "Manager / IC"),
    ("mgr_hr", "dir_hr", "HR Manager", 3, "Manager / IC"),
    ("mgr_fin", "dir_fin", "Finance Mgr", 3, "Manager / IC"),
    ("analyst_fin", "dir_fin", "Finance Analyst", 3, "Manager / IC"),
    ("mgr_log", "dir_log", "Logistics Mgr", 3, "Manager / IC"),
]
df = DataFrame(
    NODE => [r[1] for r in rows],
    PARENT => [r[2] for r in rows],
    LABEL => [r[3] for r in rows],
    LEVEL => [r[4] for r in rows],
    BAND => [r[5] for r in rows],
)

# Plot: reads only df and the constants above
ids = string.(df[!, NODE])
# Levels become dense depths 0, 1, 2, ... in order, so any numeric level column works
level_values = sort(unique(skipmissing(df[!, LEVEL])))
levels = [ismissing(l) ? 0 : findfirst(==(l), level_values) - 1 for l in df[!, LEVEL]]
# A missing or unknown parent makes the row a root
parents = [ismissing(p) || !(string(p) in ids) ? "" : string(p) for p in df[!, PARENT]]
children = Dict(id => String[] for id in ids)
for (id, parent) in zip(ids, parents)
    parent != "" && push!(children[parent], id)
end

# Tree layout: leaves get sequential x in table order, parents average their children
const LEAF_SPACING  = 1.0
const LEVEL_SPACING = 1.6
const BOX_W = 0.87 * LEAF_SPACING
const BOX_H = 0.42 * LEVEL_SPACING

x_pos = Dict{String,Float64}()
leaves = [id for id in ids if isempty(children[id])]
for (i, id) in enumerate(leaves)
    x_pos[id] = i * LEAF_SPACING
end
for lvl in sort(unique(levels); rev = true)
    for (id, l) in zip(ids, levels)
        l == lvl && !isempty(children[id]) && (x_pos[id] = mean(x_pos[k] for k in children[id]))
    end
end
y_pos = Dict(id => -l * LEVEL_SPACING for (id, l) in zip(ids, levels))
level_of = Dict(zip(ids, levels))

# Thicker borders at senior levels reinforce the hierarchy beyond colour alone
stroke_width(level) = max(3.2 - 0.4 * level, 1.2)

# --- Figure --------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "network-hierarchical · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

# Edges: straight lines from parent box bottom to child box top, drawn first.
# Thinner and more transparent where a parent has many children.
for (id, parent) in zip(ids, parents)
    parent == "" && continue
    nsiblings  = length(children[parent])
    edge_alpha = clamp(0.6 - 0.04 * (nsiblings - 1), 0.35, 0.6)
    edge_width = clamp(1.8 - 0.15 * (nsiblings - 1), 1.1, 1.8)
    lines!(
        ax, [x_pos[parent], x_pos[id]], [y_pos[parent] - BOX_H / 2, y_pos[id] + BOX_H / 2];
        color = (INK_SOFT, edge_alpha), linewidth = edge_width,
    )
end

# Nodes: one box per row, border coloured by level
for (id, label) in zip(ids, coalesce.(df[!, LABEL], ""))
    x, y, lvl = x_pos[id], y_pos[id], level_of[id]
    poly!(
        ax, Rect2f(x - BOX_W / 2, y - BOX_H / 2, BOX_W, BOX_H);
        color       = ELEVATED_BG,
        strokecolor = IMPRINT_PALETTE[mod1(lvl + 1, length(IMPRINT_PALETTE))],
        strokewidth = stroke_width(lvl),
    )
    text!(ax, x, y; text = string(label), color = INK, fontsize = 12, align = (:center, :center))
end

xs, ys = values(x_pos), values(y_pos)
xlims!(ax, minimum(xs) - BOX_W / 2 - 0.6, maximum(xs) + BOX_W / 2 + 0.6)
ylims!(ax, minimum(ys) - BOX_H / 2 - 0.2, maximum(ys) + BOX_H / 2 + 0.35)

# Legend: organizational level key, one entry per level in level order
level_ids = sort(unique(levels))
level_names = [string(coalesce(df[findfirst(==(l), levels), BAND], "")) for l in level_ids]
legend_elems = [
    PolyElement(color = ELEVATED_BG, strokecolor = IMPRINT_PALETTE[mod1(l + 1, length(IMPRINT_PALETTE))], strokewidth = stroke_width(l))
    for l in level_ids
]
Legend(
    fig[1, 2], legend_elems, level_names, LEVEL;
    framevisible = false,
    labelcolor   = INK,
    titlecolor   = INK,
    labelsize    = 13,
    titlesize    = 14,
    patchsize    = (18, 18),
)
colsize!(fig.layout, 1, Relative(0.87))

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
