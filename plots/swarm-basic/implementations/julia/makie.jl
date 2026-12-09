# anyplot.ai
# swarm-basic: Basic Swarm Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-26

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ----
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — one colour per department, brand green first
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (always first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const DEPARTMENT = "Department"                # role: category
const SCORE = "Performance Score (0–100)"      # role: value

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
Random.seed!(42)
departments = ["Engineering", "Sales", "Support", "Marketing"]
group_sizes = [45, 52, 38, 47]
group_means = [78.0, 71.0, 82.0, 75.0]
group_stds  = [7.0, 11.0, 5.5, 9.0]
df = DataFrame(
    DEPARTMENT => reduce(vcat, fill.(departments, group_sizes)),
    SCORE => reduce(vcat, [clamp.(randn(n) .* s .+ m, 0.0, 100.0)
                           for (n, m, s) in zip(group_sizes, group_means, group_stds)]),
)

# Plot: reads only df and the constants above
# Rows with a score; categories keep their order of first appearance
rows = dropmissing(df, [DEPARTMENT, SCORE])
categories = unique(rows[!, DEPARTMENT])

# Swarm layout: Makie has no beeswarm, so each point takes the nearest free
# sideways slot (greedy, in value order) while keeping its true value on the
# vertical axis. The collision test uses separate x/y thresholds because the
# two axes carry different units.
score_span = maximum(rows[!, SCORE]) - minimum(rows[!, SCORE])
min_dist_y = score_span / 55   # vertical distance below which points compete for space
step_x     = 0.055             # sideways slot width (category-axis units)

swarm_x = zeros(nrow(rows))
group = zeros(Int, nrow(rows))
group_medians = Float64[]
max_offset = 0.0

for (group_index, category) in enumerate(categories)
    members = findall(==(category), rows[!, DEPARTMENT])
    scores = rows[members, SCORE]
    placed_offsets = Float64[]
    placed_scores = Float64[]
    offsets = zeros(length(members))

    for i in sortperm(scores)
        level = 0
        chosen_offset = 0.0
        while true
            candidates = level == 0 ? (0.0,) : (level * step_x, -level * step_x)
            free_slot = findfirst(candidates) do candidate
                !any(j -> abs(placed_scores[j] - scores[i]) < min_dist_y &&
                          abs(placed_offsets[j] - candidate) < step_x,
                     eachindex(placed_scores))
            end
            if free_slot !== nothing
                chosen_offset = candidates[free_slot]
                break
            end
            level += 1
        end
        offsets[i] = chosen_offset
        push!(placed_offsets, chosen_offset)
        push!(placed_scores, scores[i])
    end

    swarm_x[members] = group_index .+ offsets
    group[members] = fill(group_index, length(members))
    push!(group_medians, median(scores))
    global max_offset = max(max_offset, maximum(abs, offsets))
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "swarm-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DEPARTMENT,
    ylabel             = SCORE,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible  = false,
    xticks             = (1:length(categories), categories),
)

scatter!(ax, swarm_x, rows[!, SCORE];
         color = IMPRINT_PALETTE[mod1.(group, length(IMPRINT_PALETTE))], markersize = 11,
         strokewidth = 0.75, strokecolor = INK)

# Subtle median marker per department
for (group_index, group_median) in enumerate(group_medians)
    lines!(ax, [group_index - 0.32, group_index + 0.32], [group_median, group_median];
           color = INK, linewidth = 2.5)
end

# Symmetric padding derived from the widest swarm actually placed
pad = max(max_offset, 0.32) + 0.12
xlims!(ax, 1 - pad, length(categories) + pad)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
