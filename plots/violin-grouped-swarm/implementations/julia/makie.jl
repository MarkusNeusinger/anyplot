# anyplot.ai
# violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 87/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const TASK_TYPE = "Task Type"               # role: category
const EXPERTISE = "Expertise Level"         # role: group
const RESPONSE_TIME = "Response Time (ms)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("times.csv", DataFrame)
Random.seed!(42)
task_types = ["Search", "Compute", "Render"]
expertise_levels = ["Junior", "Senior"]
n_per_group = 40

log_median = Dict("Search" => 4.2, "Compute" => 4.6, "Render" => 5.0)
log_spread = Dict("Search" => 0.28, "Compute" => 0.3, "Render" => 0.33)
expertise_shift = Dict("Junior" => 0.25, "Senior" => -0.15)

tasks = String[]
levels = String[]
times = Float64[]
for task in task_types, level in expertise_levels
    append!(tasks, fill(task, n_per_group))
    append!(levels, fill(level, n_per_group))
    append!(times, exp.(log_median[task] .+ expertise_shift[level] .+ log_spread[task] .* randn(n_per_group)))
end
df = DataFrame(TASK_TYPE => tasks, EXPERTISE => levels, RESPONSE_TIME => times)

# Plot: reads only df and the constants above
rows = dropmissing(df, [TASK_TYPE, EXPERTISE, RESPONSE_TIME])
categories = unique(rows[!, TASK_TYPE])
groups = unique(rows[!, EXPERTISE])
task_idx = [findfirst(==(t), categories) for t in rows[!, TASK_TYPE]]
group_idx = [findfirst(==(g), groups) for g in rows[!, EXPERTISE]]
response_time = Float64.(rows[!, RESPONSE_TIME])
point_color = [IMPRINT_PALETTE[i] for i in group_idx]

# --- Dodge geometry (mirrors Makie's internal violin dodge math, so swarm
# points line up with their violin's footprint) ------------------------------
const GAP = 0.2
const DODGE_GAP = 0.05
n_dodge = length(groups)

scale_width(dodge_gap, n_dodge) = (1 - (n_dodge - 1) * dodge_gap) / n_dodge
shift_dodge(i, dodge_width, dodge_gap) = (dodge_width - 1) / 2 + (i - 1) * (dodge_width + dodge_gap)

violin_slot_width = (1 - GAP) * scale_width(DODGE_GAP, n_dodge)
slot_center(task, group) = task + (1 - GAP) * shift_dodge(group, scale_width(DODGE_GAP, n_dodge), DODGE_GAP)

# --- Beeswarm layout: bin observations by value, spread symmetrically
# around the violin's dodge slot so overlapping points fan out sideways. ----
function beeswarm_offsets(values, nbins, step, max_offset)
    ymin, ymax = extrema(values)
    binwidth = (ymax - ymin) / nbins
    order = sortperm(values)
    bin_counts = zeros(Int, nbins)
    offsets = zeros(length(values))
    for i in order
        b = binwidth > 0 ? clamp(floor(Int, (values[i] - ymin) / binwidth) + 1, 1, nbins) : 1
        c = bin_counts[b]
        rank = (c + 1) ÷ 2
        side = iseven(c) ? 1 : -1
        offsets[i] = clamp(side * rank * step, -max_offset, max_offset)
        bin_counts[b] += 1
    end
    return offsets
end

swarm_x = zeros(length(response_time))
max_swarm_offset = violin_slot_width / 2 * 0.85
for ti in eachindex(categories), gi in eachindex(groups)
    mask = (task_idx .== ti) .& (group_idx .== gi)
    any(mask) || continue
    offsets = beeswarm_offsets(response_time[mask], 16, 0.018, max_swarm_offset)
    swarm_x[mask] .= slot_center(ti, gi) .+ offsets
end

title_str = "violin-grouped-swarm · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TASK_TYPE,
    ylabel             = RESPONSE_TIME,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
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
    xticks             = (1:length(categories), categories),
    limits             = (0.5, length(categories) + 0.5, nothing, nothing),
)

violin!(
    ax, task_idx, response_time;
    dodge = group_idx, n_dodge = n_dodge, gap = GAP, dodge_gap = DODGE_GAP,
    color = [RGBAf(c.r, c.g, c.b, 0.5) for c in point_color],
    strokecolor = INK_SOFT, strokewidth = 1, datalimits = (0, Inf),
)

scatter!(
    ax, swarm_x, response_time;
    color = point_color, markersize = 6, strokewidth = 0.5, strokecolor = PAGE_BG,
)

# --- Focal annotation: call out the group with the widest spread -----------
spreads = [
    (maximum(response_time[m]) - minimum(response_time[m]), ti, gi) for ti in eachindex(categories),
    gi in eachindex(groups) for m in [(task_idx .== ti) .& (group_idx .== gi)] if any(m)
]
_, focal_task, focal_level = maximum(spreads)
focal_mask = (task_idx .== focal_task) .& (group_idx .== focal_level)
text!(
    ax, slot_center(focal_task, focal_level), maximum(response_time[focal_mask]);
    text = "Widest spread", align = (:left, :bottom), offset = (10, 2),
    color = INK_SOFT, fontsize = 11, font = :italic,
)

legend_elements = [MarkerElement(color = IMPRINT_PALETTE[i], marker = :circle, markersize = 14) for i in eachindex(groups)]
Legend(
    fig[1, 2], legend_elements, groups, EXPERTISE;
    labelcolor = INK_SOFT, titlecolor = INK, framevisible = false,
    labelsize = 12, titlesize = 14,
)
colsize!(fig.layout, 2, Fixed(160))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
