# anyplot.ai
# alluvial-opinion-flow: Opinion Flow Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-08-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — canonical order, position 1 always brand green
IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
STABLE_ALPHA  = 0.80  # opacity of respondents who stay in their category
CHANGER_ALPHA = 0.30  # opacity of respondents who change category
NET_ALPHA     = 0.60  # opacity of the dominant net flows between categories
NET_TOP       = 2     # how many net flows per wave transition are highlighted

# Columns: set these to your table's column names
const WAVE        = "Source wave"      # role: wave
const NEXT_WAVE   = "Target wave"      # role: extra
const SOURCE      = "Source opinion"   # role: source_category
const TARGET      = "Target opinion"   # role: target_category
const FLOW_COUNT  = "Respondents"      # role: flow_count

# Data: replace this block with your own table, for example df = CSV.read("flows.csv", DataFrame)
# Quarterly political opinion survey, 1000 respondents tracked across 4 waves
Random.seed!(42)
sample_waves = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"]
sample_cats  = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
counts       = [230, 260, 220, 180, 110]

# Diagonal-heavy transition matrix: most respondents stay put, some drift to
# neighboring categories, few make large jumps — a realistic opinion-survey pattern.
base_transition = [
    0.78 0.14 0.05 0.02 0.01
    0.10 0.70 0.14 0.05 0.01
    0.03 0.12 0.68 0.12 0.05
    0.01 0.05 0.14 0.68 0.12
    0.01 0.02 0.05 0.14 0.78
]

rows = NamedTuple[]
for w in 1:(length(sample_waves) - 1)
    noise      = 0.03 .* (rand(length(sample_cats), length(sample_cats)) .- 0.5)
    transition = max.(base_transition .+ noise, 0.0)
    transition = transition ./ sum(transition; dims = 2)

    flows = zeros(Int, length(sample_cats), length(sample_cats))
    for s in eachindex(sample_cats)
        remaining = counts[s]
        for t in 1:(length(sample_cats) - 1)
            take        = min(round(Int, counts[s] * transition[s, t]), remaining)
            flows[s, t] = take
            remaining  -= take
        end
        flows[s, end] = remaining
    end
    for s in eachindex(sample_cats), t in eachindex(sample_cats)
        push!(rows, (a = sample_waves[w], b = sample_waves[w + 1], c = sample_cats[s], d = sample_cats[t], n = flows[s, t]))
    end
    counts .= vec(sum(flows; dims = 1))
end

df = DataFrame(
    WAVE       => [r.a for r in rows],
    NEXT_WAVE  => [r.b for r in rows],
    SOURCE     => [r.c for r in rows],
    TARGET     => [r.d for r in rows],
    FLOW_COUNT => [r.n for r in rows],
)

# Plot: reads only df and the constants above
waves = vcat(unique(df[!, WAVE]), unique(df[!, NEXT_WAVE])[end])
cats  = unique(vcat(df[!, SOURCE], df[!, TARGET]))
n_wave = length(waves)
n_cat  = length(cats)
colors = [IMPRINT_PALETTE[mod1(c, length(IMPRINT_PALETTE))] for c in 1:n_cat]

# Transition matrices per wave step, and respondent totals per category and wave
flow_counts = [zeros(n_cat, n_cat) for _ in 1:(n_wave - 1)]
for row in eachrow(dropmissing(df))
    w = findfirst(==(row[WAVE]), waves)
    s = findfirst(==(row[SOURCE]), cats)
    t = findfirst(==(row[TARGET]), cats)
    flow_counts[w][s, t] += row[FLOW_COUNT]
end
wave_counts = [
    w < n_wave ? vec(sum(flow_counts[w]; dims = 2)) : vec(sum(flow_counts[end]; dims = 1))
    for w in 1:n_wave
]

# Dominant net flows per transition: the largest differences between the two
# directions of a category pair, drawn from the larger side to the smaller one.
net_flows = [Tuple{Int, Int, Float64}[] for _ in 1:(n_wave - 1)]
for w in 1:(n_wave - 1)
    pairs = Tuple{Int, Int, Float64}[]
    for i in 1:n_cat, j in (i + 1):n_cat
        d = flow_counts[w][i, j] - flow_counts[w][j, i]
        d == 0 && continue
        push!(pairs, d > 0 ? (i, j, d) : (j, i, -d))
    end
    sort!(pairs; by = p -> p[3], rev = true)
    net_flows[w] = pairs[1:min(NET_TOP, length(pairs))]
end

# Layout — stack category nodes per wave column; node_gap reserves whitespace
# above each node for its respondent-count label.
total       = maximum(sum.(wave_counts))
node_gap    = 0.07 * total
x_positions = collect(1.0:n_wave)
half_width  = 0.09

node_tops    = Matrix{Float64}(undef, n_wave, n_cat)
node_bottoms = Matrix{Float64}(undef, n_wave, n_cat)

for w in 1:n_wave
    y_cursor = sum(wave_counts[w]) + node_gap * (n_cat - 1)
    for c in 1:n_cat
        node_tops[w, c]    = y_cursor
        node_bottoms[w, c] = y_cursor - wave_counts[w][c]
        y_cursor          -= wave_counts[w][c] + node_gap
    end
end

max_top  = maximum(node_tops)
header_y = max_top + 0.065 * total

title_str      = "Political Opinion Survey · alluvial-opinion-flow · julia · makie · anyplot.ai"
title_default  = 20
title_floor    = 14
title_ratio    = length(title_str) > 67 ? 67 / length(title_str) : 1.0
title_fontsize = max(title_floor, round(Int, title_default * title_ratio))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title               = title_str,
    titlesize           = title_fontsize,
    titlecolor          = INK,
    backgroundcolor     = PAGE_BG,
    xticksvisible       = false,
    xticklabelsvisible  = false,
    yticksvisible       = false,
    yticklabelsvisible  = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
)

xlims!(ax, x_positions[1] - 0.85, x_positions[end] + 0.85)
ylims!(ax, -0.075 * total, max_top + 0.11 * total)

# Flows — smoothstep ribbons; opacity distinguishes stable respondents (same
# category both waves) from changers, per spec. Dominant net flows are
# stronger and outlined.
net_labels = Tuple{Float64, Float64, Float64}[]
for w in 1:(n_wave - 1)
    left_cursor  = copy(node_tops[w, :])
    right_cursor = copy(node_tops[w + 1, :])

    for s in 1:n_cat, t in 1:n_cat
        count = flow_counts[w][s, t]
        count == 0 && continue

        y0_top = left_cursor[s]
        y0_bot = y0_top - count
        left_cursor[s] = y0_bot

        y1_top = right_cursor[t]
        y1_bot = y1_top - count
        right_cursor[t] = y1_bot

        x0   = x_positions[w] + half_width
        x1   = x_positions[w + 1] - half_width
        xs   = range(x0, x1; length = 40)
        ts   = range(0.0, 1.0; length = 40)
        ease = @. ts^2 * (3 - 2 * ts)

        top_curve = y0_top .+ (y1_top - y0_top) .* ease
        bot_curve = y0_bot .+ (y1_bot - y0_bot) .* ease

        net_idx = findfirst(p -> p[1] == s && p[2] == t, net_flows[w])
        flow_alpha = s == t ? STABLE_ALPHA : (net_idx === nothing ? CHANGER_ALPHA : NET_ALPHA)
        band!(ax, xs, bot_curve, top_curve; color = (colors[s], flow_alpha))

        if net_idx !== nothing
            lines!(ax, xs, top_curve; color = INK_SOFT, linewidth = 1.2)
            lines!(ax, xs, bot_curve; color = INK_SOFT, linewidth = 1.2)
            push!(net_labels, ((x0 + x1) / 2, (top_curve[20] + bot_curve[20]) / 2, net_flows[w][net_idx][3]))
        end
    end
end

# Nodes — solid bars sized by respondent count, drawn above the flow ends.
for w in 1:n_wave, c in 1:n_cat
    x0 = x_positions[w] - half_width
    x1 = x_positions[w] + half_width
    poly!(
        ax,
        Rect2f(x0, node_bottoms[w, c], x1 - x0, node_tops[w, c] - node_bottoms[w, c]);
        color = colors[c],
        strokewidth = 0,
    )
    text!(
        ax, x_positions[w], node_tops[w, c] + 0.008 * total;
        text = string(round(Int, wave_counts[w][c])),
        align = (:center, :bottom),
        fontsize = 15,
        color = INK,
    )
end

# Net-flow labels — on top of every ribbon, on a page-colored chip for legibility.
for (lx, ly, net) in net_labels
    poly!(ax, Rect2f(lx - 0.065, ly - 0.016 * total, 0.13, 0.032 * total); color = (PAGE_BG, 0.85), strokewidth = 0)
    text!(
        ax, lx, ly;
        text = "net +$(round(Int, net))",
        align = (:center, :center),
        fontsize = 14,
        font = :bold,
        color = INK,
    )
end

# Column headers — one per wave, above the tallest column.
for w in 1:n_wave
    text!(
        ax, x_positions[w], header_y;
        text = waves[w],
        align = (:center, :bottom),
        fontsize = 17,
        color = INK,
        font = :bold,
    )
end

# Category names — labeled once on each outer column to avoid mid-chart clutter;
# the Imprint color already carries the identity across the interior waves.
for c in 1:n_cat
    y_mid_left = (node_tops[1, c] + node_bottoms[1, c]) / 2
    text!(
        ax, x_positions[1] - half_width - 0.06, y_mid_left;
        text = cats[c],
        align = (:right, :center),
        fontsize = 16,
        color = INK,
    )

    y_mid_right = (node_tops[n_wave, c] + node_bottoms[n_wave, c]) / 2
    text!(
        ax, x_positions[n_wave] + half_width + 0.06, y_mid_right;
        text = cats[c],
        align = (:left, :center),
        fontsize = 16,
        color = INK,
    )
end

# Reading guide — what opacity and outline encode
text!(
    ax, x_positions[1] - 0.8, -0.06 * total;
    text = "Respondents per opinion at each wave · solid ribbons stayed, faded ribbons changed, outlined ribbons mark the largest net drift between two opinions",
    align = (:left, :center),
    fontsize = 14,
    color = INK_SOFT,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
