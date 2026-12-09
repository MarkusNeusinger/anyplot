# anyplot.ai
# network-bipartite: Bipartite Network Graph
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE = "Gene"                 # role: source
const TARGET = "Disease"              # role: target
const WEIGHT = "Association strength" # role: weight

# Data: replace this block with your own edge list, for example df = CSV.read("edges.csv", DataFrame)
Random.seed!(42)
genes = ["APOE", "TP53", "BRCA1", "BRCA2", "MTHFR", "CFTR", "HTT", "LRRK2",
         "PSEN1", "SOD1", "FMR1", "DMD", "HBB", "INS"]
diseases = ["Alzheimer's Disease", "Breast Cancer", "Cystic Fibrosis",
            "Huntington's Disease", "Parkinson's Disease", "ALS",
            "Fragile X Syndrome", "Muscular Dystrophy", "Sickle Cell Anemia",
            "Type 1 Diabetes"]
# Well-documented gene-disease associations come first and carry the strong weights;
# every gene then gets one or two weaker secondary links drawn at random.
known = ["APOE" => "Alzheimer's Disease", "TP53" => "Breast Cancer", "BRCA1" => "Breast Cancer",
         "BRCA2" => "Breast Cancer", "MTHFR" => "Alzheimer's Disease", "CFTR" => "Cystic Fibrosis",
         "HTT" => "Huntington's Disease", "LRRK2" => "Parkinson's Disease",
         "PSEN1" => "Alzheimer's Disease", "SOD1" => "ALS", "FMR1" => "Fragile X Syndrome",
         "DMD" => "Muscular Dystrophy", "HBB" => "Sickle Cell Anemia", "INS" => "Type 1 Diabetes"]
edge_gene    = String[]
edge_disease = String[]
edge_weight  = Float64[]
for (gene, disease) in known
    push!(edge_gene, gene)
    push!(edge_disease, disease)
    push!(edge_weight, 0.7 + 0.3 * rand())
end
for gene in genes
    linked = [d for (g, d) in zip(edge_gene, edge_disease) if g == gene]
    others = [d for d in diseases if !(d in linked)]
    for di in randperm(length(others))[1:rand(1:3)]
        push!(edge_gene, gene)
        push!(edge_disease, others[di])
        push!(edge_weight, 0.3 + 0.35 * rand())
    end
end
df = DataFrame(SOURCE => edge_gene, TARGET => edge_disease, WEIGHT => edge_weight)

# Plot: reads only df and the constants above
rows = dropmissing(df, [SOURCE, TARGET, WEIGHT])  # an edge with a missing cell is not drawn
set_a = unique(rows[!, SOURCE])
set_b = unique(rows[!, TARGET])
n_a, n_b = length(set_a), length(set_b)
idx_a = [findfirst(==(g), set_a) for g in rows[!, SOURCE]]
idx_b = [findfirst(==(d), set_b) for d in rows[!, TARGET]]

degree_a = [count(==(i), idx_a) for i in 1:n_a]
degree_b = [count(==(i), idx_b) for i in 1:n_b]

# Two columns, each centred vertically, first node on top
x_a = fill(0.0, n_a)
x_b = fill(1.0, n_b)
y_a = [(n_a - 1) / 2 - (i - 1) for i in 1:n_a]
y_b = [(n_b - 1) / 2 - (i - 1) for i in 1:n_b]

weights = rows[!, WEIGHT]
min_w, max_w = minimum(weights), maximum(weights)

fig = Figure(
    size            = (1600, 900),
    backgroundcolor = PAGE_BG,
)

title_str = "network-bipartite · julia · makie · anyplot.ai"
max_y = (max(n_a, n_b) - 1) / 2 + 1.5

ax = Axis(
    fig[1, 1];
    title               = title_str,
    titlesize           = 20,
    titlecolor          = INK,
    backgroundcolor     = PAGE_BG,
    xgridvisible        = false,
    ygridvisible        = false,
    xticksvisible       = false,
    yticksvisible       = false,
    xticklabelsvisible  = false,
    yticklabelsvisible  = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xautolimitmargin    = (0.0, 0.0),
    yautolimitmargin    = (0.0, 0.0),
)
xlims!(ax, minimum(x_a) - 0.5, maximum(x_b) + 0.8)
ylims!(ax, -max_y, max_y)

# Edges: one vectorized linesegments! call instead of a per-edge lines! loop —
# per-segment color/linewidth vectors drive the association-strength encoding.
edge_points  = Point2f[]
edge_colors  = RGBAf[]
edge_widths  = Float64[]
for (ia, ib, w) in zip(idx_a, idx_b, weights)
    norm_w     = (w - min_w) / (max_w - min_w)
    edge_alpha = 0.12 + 0.55 * norm_w
    edge_width = 0.8 + 2.6 * norm_w
    edge_color = RGBAf(INK.r, INK.g, INK.b, edge_alpha)
    push!(edge_points, Point2f(x_a[ia], y_a[ia]), Point2f(x_b[ib], y_b[ib]))
    push!(edge_colors, edge_color, edge_color)
    push!(edge_widths, edge_width, edge_width)
end
linesegments!(ax, edge_points; color = edge_colors, linewidth = edge_widths)

# Node size encodes degree (number of connections) — highlights hub genes/diseases.
sizes_a = 18 .+ 4.0 .* degree_a
sizes_b = 18 .+ 4.0 .* degree_b

scatter!(ax, x_a, y_a;
         color = IMPRINT_PALETTE[1], markersize = sizes_a,
         strokewidth = 1.5, strokecolor = PAGE_BG, label = SOURCE * "s")
scatter!(ax, x_b, y_b;
         color = IMPRINT_PALETTE[3], markersize = sizes_b,
         strokewidth = 1.5, strokecolor = PAGE_BG, label = TARGET * "s")

text!(ax, x_a .- 0.05, y_a; text = set_a, align = (:right, :center), color = INK, fontsize = 20)
text!(ax, x_b .+ 0.05, y_b; text = set_b, align = (:left, :center), color = INK, fontsize = 20)

# Legend: the two sets plus a key for the width/opacity weight encoding
legend_elements = [
    MarkerElement(marker = :circle, color = IMPRINT_PALETTE[1], markersize = 20, strokewidth = 0),
    MarkerElement(marker = :circle, color = IMPRINT_PALETTE[3], markersize = 20, strokewidth = 0),
    LineElement(color = RGBAf(INK.r, INK.g, INK.b, 0.25), linewidth = 0.8),
    LineElement(color = RGBAf(INK.r, INK.g, INK.b, 0.67), linewidth = 3.4),
]
legend_labels = [SOURCE * "s", TARGET * "s", "Weak association", "Strong association"]
axislegend(ax, legend_elements, legend_labels; position = :ct, orientation = :horizontal,
           framevisible = false, labelcolor = INK, labelsize = 18,
           padding = (0, 0, 0, 0))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
