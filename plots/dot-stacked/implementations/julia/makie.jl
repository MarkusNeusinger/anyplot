# anyplot.ai
# dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const TARGET_BINS = 25  # values that rarely repeat are grouped into about this many bins

# 1-2-5 rounding of a positive step
nice_step(x) = (p = 10.0^floor(log10(x)); m = x / p; p * (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10))

# Columns: set these to your table's column names
const STRENGTH = "28-day cube strength (MPa)"  # role: value
const PLANT = "Batching plant"                 # role: group

# Data: replace this block with your own table, for example df = CSV.read("cube_tests.csv", DataFrame)
Random.seed!(42)
north = round.((44.0 .+ 2.6 .* randn(32)) .* 2) ./ 2
north[end] = 35.5  # one cube from a poorly compacted mould
south = round.((41.0 .+ 3.2 .* randn(38)) .* 2) ./ 2
df = DataFrame(
    STRENGTH => vcat(north, south),
    PLANT => vcat(fill("Plant North", length(north)), fill("Plant South", length(south))),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [STRENGTH, PLANT])
values = Float64.(rows[!, STRENGTH])
groups = unique(rows[!, PLANT])
group_idx = [findfirst(==(g), groups) for g in rows[!, PLANT]]
n_groups = length(groups)

# Recording step: the smallest gap between distinct values
distinct = sort(unique(values))
gaps = diff(distinct)
step = isempty(gaps) ? 1.0 : minimum(gaps)
lo_val, hi_val = extrema(values)
span = max(hi_val - lo_val, step)
width = max(step, nice_step(span / TARGET_BINS))
binned = width > step * (1 + 1e-9)
# One stack per recorded value, or bins of equal width with edges on multiples of the width
origin = binned ? floor(lo_val / width) * width : lo_val - step / 2
bin_of = floor.(Int, (values .- origin) ./ width .+ 1e-9)
centers = origin .+ (bin_of .+ 0.5) .* width

# Stack position of every dot within its group and bin
level = zeros(Int, length(values))
counts = Dict{Tuple{Int, Int}, Int}()
for i in eachindex(values)
    key = (group_idx[i], bin_of[i])
    counts[key] = get(counts, key, 0) + 1
    level[i] = counts[key]
end
tallest = [maximum(level[group_idx .== g]) for g in 1:n_groups]

unit_match = match(r"\(([^)]*)\)\s*$", STRENGTH)
unit = unit_match === nothing ? "" : " " * unit_match.captures[1]
width_text = isinteger(width) ? string(Int(width)) : string(width)
note = "One dot is one test cube" * (binned ? "  ·  Bin width: $(width_text)$(unit)" : "")

fig = Figure(size = (1600, 900), fontsize = 16, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = "dot-stacked · julia · makie · anyplot.ai",
    titlesize = 24,
    titlecolor = INK,
    titlealign = :left,
    subtitle = note,
    subtitlesize = 18,
    subtitlecolor = INK_SOFT,
    subtitlegap = 8,
    xlabel = STRENGTH,
    xlabelsize = 20,
    xlabelcolor = INK,
    xticklabelsize = 17,
    xticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    bottomspinecolor = INK_SOFT,
    leftspinevisible = false,
    topspinevisible = false,
    rightspinevisible = false,
    yticksvisible = false,
    yticklabelsvisible = false,
    ygridvisible = false,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
)
x_lo = minimum(centers) - 1.5 * width
x_hi = maximum(centers) + 1.5 * width
xlims!(ax, x_lo, x_hi)
tick_step = nice_step((x_hi - x_lo) / 12)
ax.xticks = collect(ceil(x_lo / tick_step) * tick_step:tick_step:x_hi)

# The y axis runs in screen pixels so that every dot is round and touches the one below it
Makie.update_state_before_display!(fig)
viewport = ax.scene.viewport[]
axis_w, axis_h = viewport.widths
label_band = 46.0  # room below each baseline for its group label
top_pad = 12.0
dot = min(width * axis_w / (x_hi - x_lo), (axis_h - n_groups * label_band - top_pad) / sum(tallest))
ylims!(ax, 0, axis_h)

# Groups from top to bottom in data order, each on its own baseline
baselines = zeros(n_groups)
y_cursor = 0.0
for g in n_groups:-1:1
    global y_cursor += label_band
    baselines[g] = y_cursor
    global y_cursor += tallest[g] * dot + (axis_h - n_groups * label_band - top_pad - sum(tallest) * dot) / n_groups
end

for g in 1:n_groups
    members = group_idx .== g
    lines!(ax, [x_lo, x_hi], [baselines[g], baselines[g]]; color = INK_SOFT, linewidth = 1.5)
    scatter!(
        ax, centers[members], baselines[g] .+ (level[members] .- 0.5) .* dot;
        marker = Circle, markersize = dot, markerspace = :pixel,
        color = IMPRINT_PALETTE[g], strokecolor = PAGE_BG, strokewidth = max(1.0, dot / 18),
    )
    text!(
        ax, x_lo, baselines[g];
        text = "$(groups[g]) (n = $(count(members)))",
        align = (:left, :top), offset = (6, -8),
        fontsize = 19, color = INK, font = :bold,
    )
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
