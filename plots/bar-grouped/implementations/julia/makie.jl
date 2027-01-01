# anyplot.ai
# bar-grouped: Grouped Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Value labels are as large as the axis titles.
const LABEL_SIZE = 14

# Columns: set these to your table's column names
const REGION       = "Region"          # role: category
const PRODUCT_LINE = "Product Line"    # role: group
const REVENUE      = "Revenue (\$M)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
# Quarterly hardware/software/services revenue ($M) across five regions.
# Asia-Pacific breaks the otherwise-monotonic Hardware > Software > Services
# ranking (Software leads there), keeping the comparison less predictable.
df = DataFrame(
    REGION       => repeat(["N. America", "Europe", "Asia-Pacific", "Latin America", "MEA"]; inner = 3),
    PRODUCT_LINE => repeat(["Hardware", "Software", "Services"]; outer = 5),
    REVENUE      => [42.0, 28.0, 15.0,
                     35.0, 31.0, 18.0,
                     20.0, 29.0, 12.0,
                     18.0, 14.0,  9.0,
                     12.0,  9.0,  6.0],
)

# Plot: reads only df and the constants above
categories = unique(df[!, REGION])
groups     = unique(df[!, PRODUCT_LINE])
n_cat      = length(categories)
n_grp      = length(groups)

x      = [findfirst(==(r), categories) for r in df[!, REGION]]
dodge  = [findfirst(==(g), groups) for g in df[!, PRODUCT_LINE]]
height = coalesce.(df[!, REVENUE], NaN)
colors = IMPRINT_PALETTE[mod1.(dodge, length(IMPRINT_PALETTE))]
top    = maximum(skipmissing(df[!, REVENUE]))

# Round tick step: tens up to 50, wider 1-2-5 steps on longer axes.
tick_step = let raw = top / 5, mag = 10.0^floor(log10(raw)), f = raw / mag
    Int(max(10, mag * (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10)))
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bar-grouped · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = REGION,
    ylabel            = REVENUE,
    xlabelsize        = LABEL_SIZE,
    ylabelsize        = LABEL_SIZE,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
    yticks            = 0:tick_step:(tick_step * ceil(Int, top / tick_step)),
)

bars = barplot!(
    ax, x, height;
    dodge     = dodge,
    color     = colors,
    width     = 0.85,
    dodge_gap = 0.03,
    gap       = 0.25,
)

ax.xticks = (1:n_cat, categories)

# --- Data storytelling: the leading region's total, as a note above its bars ---
rows_of     = [findall(==(c), df[!, REGION]) for c in categories]
totals      = [sum(skipmissing(df[r, REVENUE])) for r in rows_of]
max_per_cat = [maximum(skipmissing(df[r, REVENUE])) for r in rows_of]
top_idx     = argmax(totals)

# Set explicitly *after* every bar has been added, so no later autolimits
# recompute can shrink the headroom the labels need.
ylims!(ax, 0, top * 1.238)
Makie.update_state_before_display!(fig)

# --- Value labels: each bar's own value, centered above its upper edge ---
# Above 25 bars the numbers would crowd each other, so none are drawn.
rects    = bars.plots[1][1][]
show_val = length(rects) <= 25 ? findall(r -> isfinite(r.widths[2]), rects) : Int[]

# Data units per pixel, to size page-colored patches that keep grid lines out of the numbers.
limits   = ax.finallimits[]
vp       = ax.scene.viewport[]
x_per_px = limits.widths[1] / vp.widths[1]
y_per_px = limits.widths[2] / vp.widths[2]
pad_px   = 0.3 * LABEL_SIZE

tag   = [string(round(Int, rects[i].widths[2])) for i in show_val]
cx    = [rects[i].origin[1] + rects[i].widths[1] / 2 for i in show_val]
ybase = [rects[i].origin[2] + rects[i].widths[2] + 0.2 * LABEL_SIZE * y_per_px for i in show_val]
half  = [(0.33 * LABEL_SIZE * length(t) + pad_px) * x_per_px for t in tag]

poly!(
    ax,
    [Rect2f(cx[k] - half[k], ybase[k] - 0.2 * pad_px * y_per_px, 2 * half[k], (LABEL_SIZE * 1.1 + pad_px) * y_per_px)
     for k in eachindex(show_val)];
    color = PAGE_BG,
)
text!(
    ax, Point2f.(cx, ybase);
    text     = tag,
    align    = (:center, :bottom),
    fontsize = LABEL_SIZE,
    color    = INK,
)

text!(
    ax, Point2f(top_idx, max_per_cat[top_idx] + top * 0.105);
    text     = "▲ leading region: \$$(round(Int, totals[top_idx]))M in total",
    align    = (:center, :bottom),
    fontsize = 12,
    color    = INK,
    font     = :bold,
)

legend_elements = [
    PolyElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor = INK, strokewidth = 1)
    for i in 1:n_grp
]
Legend(
    fig[1, 2], legend_elements, groups, PRODUCT_LINE;
    labelcolor      = INK_SOFT,
    titlecolor      = INK,
    framevisible    = false,
    backgroundcolor = PAGE_BG,
)

colgap!(fig.layout, 1, 24)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
