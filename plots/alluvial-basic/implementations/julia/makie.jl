# anyplot.ai
# alluvial-basic: Basic Alluvial Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const FROM_STAGE = "From semester"  # role: time_point
const TO_STAGE   = "To semester"    # role: next stage of the flow
const FROM_TRACK = "From track"     # role: category
const TO_TRACK   = "To track"       # role: next category of the flow
const FLOW       = "Students"       # role: flow

# Data: academic track transitions across four semesters. Replace this block with
# your own table, one row per band, for example df = CSV.read("flows.csv", DataFrame)
stage_names = ["Semester 1", "Semester 2", "Semester 3", "Semester 4"]
track_names = ["STEM", "Business", "Humanities", "Undecided"]
# moves[t][i, j]: students moving from track i (stage t) to track j (stage t+1)
moves = [
    Float64[110 15 10  5; 10 70 15  5;  5 10 60  5; 20 15 10 15],
    Float64[120 15  5  5; 10 80 15  5;  5 10 70 10; 10  8  5  7],
    Float64[130 10  3  2;  8 90 10  5;  3  7 80  5;  5  5  5 12],
]
rows = [(stage_names[t], stage_names[t + 1], track_names[i], track_names[j], moves[t][i, j])
        for t in eachindex(moves) for i in axes(moves[t], 1) for j in axes(moves[t], 2) if moves[t][i, j] > 0]
df = DataFrame(
    FROM_STAGE => [r[1] for r in rows],
    TO_STAGE   => [r[2] for r in rows],
    FROM_TRACK => [r[3] for r in rows],
    TO_TRACK   => [r[4] for r in rows],
    FLOW       => [r[5] for r in rows],
)

# Plot: reads only df and the constants above
# Stages, tracks and block sizes all come from df. A block is as tall as the
# flow leaving it (or, in the last column, the flow entering it).
flow_rows   = filter(r -> isfinite(r[FLOW]), dropmissing(df))
time_labels = unique(vcat(flow_rows[!, FROM_STAGE], flow_rows[!, TO_STAGE]))
categories  = unique(vcat(flow_rows[!, FROM_TRACK], flow_rows[!, TO_TRACK]))
nt   = length(time_labels)
ncat = length(categories)

# Imprint palette in order; the last (neutral, "Undecided"-style) track takes the muted anchor
category_colors = [k == ncat ? INK_MUTED : IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))] for k in 1:ncat]

flows = [zeros(Float64, ncat, ncat) for _ in 1:(nt - 1)]
for r in eachrow(flow_rows)
    t = findfirst(==(r[FROM_STAGE]), time_labels)
    i = findfirst(==(r[FROM_TRACK]), categories)
    j = findfirst(==(r[TO_TRACK]), categories)
    flows[t][i, j] += r[FLOW]
end

# values[t, k]: students in track k at stage t
values = zeros(Float64, nt, ncat)
for t in 1:(nt - 1)
    values[t, :] = vec(sum(flows[t]; dims = 2))
end
values[nt, :] = vec(sum(flows[nt - 1]; dims = 1))

# Stack each column's categories top-to-bottom with a fixed gap
gap = 0.016 * maximum(sum(values; dims = 2))
node_top = zeros(Float64, nt, ncat)
node_bot = zeros(Float64, nt, ncat)
for t in 1:nt
    cursor = 0.0
    for k in 1:ncat
        node_top[t, k] = cursor
        node_bot[t, k] = cursor - values[t, k]
        cursor = node_bot[t, k] - gap
    end
end

node_halfwidth = 0.06
npts = 40

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (130, 130, 10, 10),
)

ax = Axis(
    fig[1, 1];
    title              = "alluvial-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xticks             = (1:nt, time_labels),
    xticklabelsize     = 16,
    xticklabelcolor    = INK,
    xticksvisible      = false,
    yticksvisible      = false,
    yticklabelsvisible = false,
    ylabelvisible      = false,
    xgridvisible       = false,
    ygridvisible       = false,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    backgroundcolor    = PAGE_BG,
)

# Flow bands (drawn first, sit beneath the nodes). Sub-segments within a source
# node are ordered by destination category, and within a destination node by
# source category, so bands never cross their own siblings.
for t in 1:(nt - 1)
    out_cursor = copy(node_top[t, :])
    in_cursor  = copy(node_top[t + 1, :])
    for i in 1:ncat, j in 1:ncat
        f = flows[t][i, j]
        f <= 0 && continue

        src_top = out_cursor[i]
        src_bot = src_top - f
        out_cursor[i] = src_bot

        dst_top = in_cursor[j]
        dst_bot = dst_top - f
        in_cursor[j] = dst_bot

        x_left  = t + node_halfwidth
        x_right = (t + 1) - node_halfwidth
        xs = range(x_left, x_right, length = npts)
        ease = [(1 - cos(pi * (x - x_left) / (x_right - x_left))) / 2 for x in xs]
        ys_top = src_top .+ (dst_top - src_top) .* ease
        ys_bot = src_bot .+ (dst_bot - src_bot) .* ease

        band_pts = vcat(Point2f.(xs, ys_top), Point2f.(reverse(xs), reverse(ys_bot)))
        poly!(ax, band_pts; color = (category_colors[i], 0.55), strokewidth = 0)
    end
end

# Nodes (stacked category blocks per time point)
for t in 1:nt, k in 1:ncat
    corners = Point2f[
        (t - node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_bot[t, k]),
        (t - node_halfwidth, node_bot[t, k]),
    ]
    poly!(ax, corners; color = category_colors[k], strokecolor = PAGE_BG, strokewidth = 2)
end

# Category labels with counts at every block: left of the first column, right of
# all others. A page-colored halo keeps labels that sit over bands readable.
for t in 1:nt, k in 1:ncat
    y_mid = (node_top[t, k] + node_bot[t, k]) / 2
    first_col = t == 1
    x_label = first_col ? t - node_halfwidth - 0.04 : t + node_halfwidth + 0.04
    label = "$(categories[k]) ($(round(Int, values[t, k])))"
    label_align = (first_col ? :right : :left, :center)
    # Makie draws a text stroke over its fill, so the halo is its own layer beneath the label
    text!(ax, x_label, y_mid; text = label, align = label_align, color = PAGE_BG,
          fontsize = 14, strokecolor = PAGE_BG, strokewidth = 4)
    text!(ax, x_label, y_mid; text = label, align = label_align, color = INK, fontsize = 14)
end

xlims!(ax, 1 - 0.9, nt + 0.9)

legend_elems = [PolyElement(color = c) for c in category_colors]
Legend(
    fig[2, 1], legend_elems, categories, "Track";
    orientation = :horizontal, tellwidth = false, framevisible = false,
    labelcolor = INK, titlecolor = INK,
)
rowsize!(fig.layout, 2, Relative(0.08))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
