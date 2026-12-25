# anyplot.ai
# alluvial-basic: Basic Alluvial Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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
const FROM_YEAR  = "Year"        # role: time_point
const TO_YEAR    = "Next year"   # role: extra
const FROM_WAY   = "Main way"    # role: category
const TO_WAY     = "Next way"    # role: extra
const FLOW       = "Commuters"   # role: flow
const BLOCK_SIZE = "Block size"  # role: value

# Data: 600 commuters by main way to work in years 1, 3, 5 and 7. One row per band,
# with the size of the band's source block repeated on each of its rows.
# Replace this block with your own table, for example df = CSV.read("flows.csv", DataFrame)
year_names = ["Year 1", "Year 3", "Year 5", "Year 7"]
way_names  = ["Car", "Bus or rail", "Bicycle", "On foot"]
# moves[t][i, j]: commuters whose main way is i in year t and j in the next counted year
moves = [
    Float64[290 22 8 10; 10 100 5 5; 6 3 58 3; 4 10 4 62],
    Float64[272 22 8 8; 10 118 4 3; 4 3 66 2; 4 2 2 72],
    Float64[256 20 6 8; 8 128 5 4; 4 2 72 2; 4 2 3 76],
]
rows = [(year_names[t], year_names[t + 1], way_names[i], way_names[j], moves[t][i, j], sum(moves[t][i, :]))
        for t in eachindex(moves) for i in axes(moves[t], 1) for j in axes(moves[t], 2) if moves[t][i, j] > 0]
df = DataFrame(
    FROM_YEAR  => [r[1] for r in rows],
    TO_YEAR    => [r[2] for r in rows],
    FROM_WAY   => [r[3] for r in rows],
    TO_WAY     => [r[4] for r in rows],
    FLOW       => [r[5] for r in rows],
    BLOCK_SIZE => [r[6] for r in rows],
)

# Plot: reads only df and the constants above
# Years, ways and block sizes all come from df. A block is as tall as the number it
# passes on (its size column); the last year has no rows of its own, so its blocks
# are as tall as the flow entering them.
flow_rows   = filter(r -> isfinite(r[FLOW]), dropmissing(df, [FROM_YEAR, TO_YEAR, FROM_WAY, TO_WAY, FLOW]))
time_labels = unique(vcat(flow_rows[!, FROM_YEAR], flow_rows[!, TO_YEAR]))
categories  = unique(vcat(flow_rows[!, FROM_WAY], flow_rows[!, TO_WAY]))
nt   = length(time_labels)
ncat = length(categories)

# Imprint palette in order; a table with more ways than colours repeats the palette
category_colors = [IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))] for k in 1:ncat]

flows = [zeros(Float64, ncat, ncat) for _ in 1:(nt - 1)]
for r in eachrow(flow_rows)
    t = findfirst(==(r[FROM_YEAR]), time_labels)
    i = findfirst(==(r[FROM_WAY]), categories)
    j = findfirst(==(r[TO_WAY]), categories)
    flows[t][i, j] += r[FLOW]
end

# values[t, k]: commuters with way k in year t, from the block size column where the
# table gives one, otherwise from the flow leaving (or, in the last year, entering) the block
values = zeros(Float64, nt, ncat)
for t in 1:(nt - 1)
    values[t, :] = vec(sum(flows[t]; dims = 2))
end
values[nt, :] = vec(sum(flows[nt - 1]; dims = 1))
for r in eachrow(flow_rows)
    t = findfirst(==(r[FROM_YEAR]), time_labels)
    i = findfirst(==(r[FROM_WAY]), categories)
    ismissing(r[BLOCK_SIZE]) || !isfinite(r[BLOCK_SIZE]) || (values[t, i] = r[BLOCK_SIZE])
end

# Stack each column's ways top-to-bottom with a fixed gap
gap = 0.02 * maximum(sum(values; dims = 2))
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

node_halfwidth = 0.3
npts = 40

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (30, 30, 10, 10),
)

ax = Axis(
    fig[1, 1];
    title              = "alluvial-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    subtitle           = "600 commuters by main way to work; number of commuters in brackets",
    subtitlesize       = 16,
    subtitlecolor      = INK_SOFT,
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

# Flow bands (drawn first, sit beneath the blocks). Sub-segments within a source
# block are ordered by destination way, and within a destination block by
# source way, so bands never cross their own siblings.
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

# Blocks: one per way and year, each holding its name and count
rel_lum(c) = 0.2126 * (red(c) <= 0.03928 ? red(c) / 12.92 : ((red(c) + 0.055) / 1.055)^2.4) +
             0.7152 * (green(c) <= 0.03928 ? green(c) / 12.92 : ((green(c) + 0.055) / 1.055)^2.4) +
             0.0722 * (blue(c) <= 0.03928 ? blue(c) / 12.92 : ((blue(c) + 0.055) / 1.055)^2.4)
contrast_with(c, ink) = (max(rel_lum(c), rel_lum(ink)) + 0.05) / (min(rel_lum(c), rel_lum(ink)) + 0.05)
for t in 1:nt, k in 1:ncat
    corners = Point2f[
        (t - node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_bot[t, k]),
        (t - node_halfwidth, node_bot[t, k]),
    ]
    poly!(ax, corners; color = category_colors[k], strokecolor = PAGE_BG, strokewidth = 2)
    dark_ink, light_ink = colorant"#1A1A17", colorant"#FAF8F1"
    label_ink = contrast_with(category_colors[k], dark_ink) >= contrast_with(category_colors[k], light_ink) ? dark_ink : light_ink
    text!(ax, t, (node_top[t, k] + node_bot[t, k]) / 2;
          text = "$(categories[k]) ($(round(Int, values[t, k])))", align = (:center, :center),
          color = label_ink, fontsize = 20)
end

xlims!(ax, 1 - 0.5, nt + 0.5)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
