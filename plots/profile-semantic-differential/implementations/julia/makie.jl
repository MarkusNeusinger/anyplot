# anyplot.ai
# profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-24

using CairoMakie
using Colors
using DataFrames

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
const SCALE_POINTS = 1:7                 # the seven points of the rating scale
const NEUTRAL = (first(SCALE_POINTS) + last(SCALE_POINTS)) / 2
const MARKERS = [:circle, :rect, :diamond, :utriangle, :dtriangle, :pentagon, :hexagon, :star5]

# Columns: set these to your table's column names
const ITEM_ORDER = "Item order"          # role: item_order
const LEFT_POLE = "Left pole"            # role: left_pole
const RIGHT_POLE = "Right pole"          # role: right_pole
const SOURCE = "Energy source"           # role: group
const RATING = "Mean rating (1–7)"       # role: mean_rating

# Data: replace this block with your own table, for example df = CSV.read("survey.csv", DataFrame)
word_pairs = [
    ("polluting", "clean"),
    ("dangerous", "safe"),
    ("expensive", "affordable"),
    ("unreliable", "reliable"),
    ("outdated", "modern"),
    ("ugly", "attractive"),
    ("noisy", "quiet"),
    ("imported", "home-grown"),
    ("unproven", "proven"),
    ("short-lived", "long-lasting"),
]
sources = ["Offshore wind", "Nuclear power", "Natural gas"]
ratings = [
    6.3 5.1 2.4;
    5.8 3.0 4.1;
    3.6 2.7 4.4;
    4.1 6.2 5.9;
    6.4 4.6 2.5;
    4.3 2.9 3.4;
    3.9 5.4 4.2;
    5.6 4.1 2.6;
    4.2 6.0 6.3;
    5.0 5.6 3.1;
]
df = DataFrame(
    ITEM_ORDER => repeat(1:length(word_pairs), outer = length(sources)),
    LEFT_POLE => repeat(first.(word_pairs), outer = length(sources)),
    RIGHT_POLE => repeat(last.(word_pairs), outer = length(sources)),
    SOURCE => repeat(sources, inner = length(word_pairs)),
    RATING => vec(ratings),
)

# Plot: reads only df and the constants above
df = dropmissing(df, ITEM_ORDER)  # a row without a position has no place on the profile
items = sort(unique(df[!, ITEM_ORDER]))
n_rows = length(items)
row_y = Dict(item => n_rows + 1 - i for (i, item) in enumerate(items))  # first item on top
left_words = [df[findfirst(isequal(item), df[!, ITEM_ORDER]), LEFT_POLE] for item in items]
right_words = [df[findfirst(isequal(item), df[!, ITEM_ORDER]), RIGHT_POLE] for item in items]
groups = unique(df[!, SOURCE])
tick_y = [row_y[item] for item in items]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "profile-semantic-differential · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    titlegap = 34,
    xlabel = RATING,
    xlabelsize = 14,
    xlabelcolor = INK,
    xticks = SCALE_POINTS,
    xticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    yticks = (tick_y, left_words),
    yticklabelsize = 15,
    yticklabelcolor = INK,
    yticksvisible = false,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.08),
    xminorgridvisible = false,
    yminorgridvisible = false,
)
ax_right = Axis(
    fig[1, 1];
    yaxisposition = :right,
    yticks = (tick_y, right_words),
    yticklabelsize = 15,
    yticklabelcolor = INK,
    yticksvisible = false,
    backgroundcolor = :transparent,
    xticksvisible = false,
    xticklabelsvisible = false,
    xgridvisible = false,
    ygridvisible = false,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinevisible = false,
)
linkaxes!(ax, ax_right)
limits!(ax, first(SCALE_POINTS) - 0.3, last(SCALE_POINTS) + 0.3, 0.4, n_rows + 1.0)

# Neutral middle of the scale: the dashes end below the label, which sits above their end
lines!(ax, [NEUTRAL, NEUTRAL], [0.4, n_rows + 0.45]; color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.6),
    linewidth = 1.5, linestyle = :dash)
poly!(ax, Rect2f(NEUTRAL - 0.26, n_rows + 0.47, 0.52, 0.5); color = PAGE_BG)  # page-colored patch keeps the x grid line off the label
text!(ax, NEUTRAL, n_rows + 0.5; text = "neutral", align = (:center, :bottom),
    fontsize = 13, color = INK_SOFT, font = :italic)

# One profile per group: straight segments joining its rows top to bottom
for (g, group) in enumerate(groups)
    rows = df[isequal.(df[!, SOURCE], group), :]
    rows = rows[sortperm(rows[!, ITEM_ORDER]), :]
    y = [row_y[item] for item in rows[!, ITEM_ORDER]]
    x = coalesce.(rows[!, RATING], NaN)
    color = IMPRINT_PALETTE[g]
    lines!(ax, x, y; color = (color, 0.85), linewidth = 3)
    scatter!(ax, x, y; color = color, marker = MARKERS[mod1(g, length(MARKERS))],
        markersize = 20, strokecolor = PAGE_BG, strokewidth = 2)
end

Legend(
    fig[2, 1],
    [[LineElement(color = IMPRINT_PALETTE[g], linewidth = 3),
      MarkerElement(color = IMPRINT_PALETTE[g], marker = MARKERS[mod1(g, length(MARKERS))],
          markersize = 20, strokecolor = PAGE_BG, strokewidth = 2)] for g in eachindex(groups)],
    string.(groups),
    SOURCE;
    orientation = :horizontal,
    titleposition = :left,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 15,
    titlesize = 15,
    patchsize = (40, 20),
    colgap = 28,
)
rowgap!(fig.layout, 1, 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
