# anyplot.ai
# tree-phylogenetic: Phylogenetic Tree Diagram
# Library: makie 0.24 | Julia 1.11
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one position per highlighted clade
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
# (PARENT holds the row number of the parent node, 0 for the root; TIP is empty for internal nodes; CLADE is empty when not highlighted)
const PARENT = "Parent row"                   # role: newick_string
const BRANCH = "Branch length (subst./site)"  # role: branch_lengths
const TIP = "Species"                         # role: species_names
const CLADE = "Clade"                         # role: newick_string

# Data: carnivoran phylogeny, one row per node, parents listed before their children
df = DataFrame(
    PARENT => [0, 1, 2, 3, 4, 4, 3, 2, 8, 8, 1, 11, 12, 12, 11, 15, 16, 16, 15, 19, 19],
    BRANCH => [0.0, 0.050, 0.060, 0.020, 0.012, 0.012, 0.045, 0.040, 0.060, 0.060,
               0.040, 0.075, 0.035, 0.065, 0.030, 0.055, 0.030, 0.050, 0.050, 0.045, 0.050],
    TIP => ["", "", "", "", "Lion", "Tiger", "Domestic Cat", "", "Spotted Hyena", "Meerkat",
            "", "", "Gray Wolf", "Red Fox", "", "", "Brown Bear", "Giant Panda", "",
            "Harbor Seal", "Walrus"],
    CLADE => ["", "", "Felidae", "Felidae", "Felidae", "Felidae", "Felidae", "", "", "",
              "", "Canidae", "Canidae", "Canidae", "", "Ursidae", "Ursidae", "Ursidae",
              "Pinnipeds", "Pinnipeds", "Pinnipeds"],
)

# Plot: reads only df and the constants above
parent = df[!, PARENT]
n = nrow(df)
is_tip = .!isempty.(df[!, TIP])

# x is the cumulative branch length from the root; y is the tip rank, with each
# internal node at the mean of its children (children always follow their parent)
x = zeros(n)
for i in 2:n
    x[i] = x[parent[i]] + df[i, BRANCH]
end
y = zeros(n)
y[is_tip] = (sum(is_tip):-1:1)
for i in n:-1:1
    is_tip[i] || (y[i] = mean(y[findall(==(i), parent)]))
end

clades = unique(filter(!isempty, df[!, CLADE]))
edge_color = [isempty(c) ? INK_SOFT : IMPRINT_PALETTE[findfirst(==(c), clades)] for c in df[!, CLADE]]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = "tree-phylogenetic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -0.004, maximum(x) * 1.3)
ylims!(ax, -0.8, sum(is_tip) + 0.6)

# Branches: a horizontal segment per node and a vertical connector per internal node
for i in 2:n
    lines!(ax, [x[parent[i]], x[i]], [y[i], y[i]]; color = edge_color[i], linewidth = 3)
end
for i in findall(.!is_tip)
    kids = findall(==(i), parent)
    lines!(ax, [x[i], x[i]], [minimum(y[kids]), maximum(y[kids])]; color = edge_color[i], linewidth = 3)
end

# Tips and species labels
scatter!(ax, x[is_tip], y[is_tip]; color = edge_color[is_tip], markersize = 14, strokewidth = 1.5, strokecolor = PAGE_BG)
text!(
    ax, x[is_tip] .+ maximum(x) * 0.02, y[is_tip];
    text = df[is_tip, TIP], align = (:left, :center), fontsize = 16, color = INK,
)

# Scale bar, drawn to the same scale as the branches
scale_len = 0.05
scale_y = -0.2
lines!(ax, [0.0, scale_len], [scale_y, scale_y]; color = INK_SOFT, linewidth = 2.5)
lines!(ax, [0.0, 0.0], [scale_y - 0.12, scale_y + 0.12]; color = INK_SOFT, linewidth = 2.5)
lines!(ax, [scale_len, scale_len], [scale_y - 0.12, scale_y + 0.12]; color = INK_SOFT, linewidth = 2.5)
text!(
    ax, scale_len / 2, scale_y - 0.3;
    text = "$(scale_len) substitutions / site", align = (:center, :top), fontsize = 14, color = INK_SOFT,
)

# Clade legend
Legend(
    fig[1, 2],
    [LineElement(color = c, linewidth = 4) for c in vcat(IMPRINT_PALETTE[eachindex(clades)], [INK_SOFT])],
    vcat(clades, ["Other carnivorans"]),
    CLADE;
    framevisible = false, labelcolor = INK, titlecolor = INK, labelsize = 16, titlesize = 16,
    backgroundcolor = PAGE_BG, valign = :center, tellheight = false,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
