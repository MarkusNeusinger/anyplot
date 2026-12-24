# anyplot.ai
# bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 87/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
nice_step(raw) = (m = 10.0^floor(log10(raw)); f = raw / m; (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * m)

# Columns: set these to your table's column names
const LAKE = "Survey lake"              # role: category
const SWANS = "Whooper swans counted"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("swans.csv", DataFrame)
df = DataFrame(
    LAKE => ["Loch Arrin", "Mere Fold", "Lower Fen Pool", "Saltmarsh Lagoon",
             "Black Moss Reservoir", "Heron Flash", "Willow Carr Pond", "Stonebridge Lake"],
    SWANS => [14, 27, 0, 38, 812, 21, 33, 9],
)

# Plot: reads only df and the constants above
names_raw = string.(df[!, LAKE])
vals = df[!, SWANS]
n = length(names_raw)
xs = collect(1:n)
has = .!ismissing.(vals)
v = Float64.(coalesce.(vals, NaN))

# Skipped range: the widest gap between the sorted values, rounded to whole ticks inside it
sorted = sort(Float64.(collect(skipmissing(vals))))
gi = argmax(diff(sorted))
lo_val, hi_val = sorted[gi], sorted[gi + 1]
step = nice_step(max(lo_val, 1.0) / 4)
low_lim = ceil((lo_val + 1.5 * step) / step) * step
up_lim = max(floor((hi_val - 1.5 * step) / step) * step, low_lim + step)
top = ceil((sorted[end] + 1.2 * step) / step) * step
# The lower part keeps at least half of the axis height
low_lim = min(max(low_lim, top - up_lim), max(up_lim - step, low_lim))
low_span, up_span = low_lim, top - up_lim
cut = has .& (v .> up_lim)

wrap(s) = length(s) <= 12 || !occursin(' ', s) ? s :
    (sp = findall(==(' '), s); i = sp[argmin(abs.(sp .- length(s) / 2))]; s[1:i-1] * "\n" * s[i+1:end])
labels = wrap.(names_raw)
fmt(x) = isinteger(x) ? string(Int(x)) : string(round(x; digits = 1))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
common = (
    backgroundcolor = PAGE_BG,
    ylabelcolor = INK, xlabelcolor = INK,
    xticklabelcolor = INK_SOFT, yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT, ytickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    rightspinevisible = false, topspinevisible = false,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false, yminorgridvisible = false,
    yticklabelsize = 16, xticklabelsize = 16,
    yticklabelpad = 12,
    spinewidth = 1.5,
)
ax_up = Axis(
    fig[1, 2];
    common...,
    title = "bar-broken-axis · julia · makie · anyplot.ai",
    titlesize = 22, titlecolor = INK,
    subtitle = "Axis skips $(fmt(low_lim)) to $(fmt(up_lim))",
    subtitlesize = 17, subtitlecolor = INK_SOFT,
    bottomspinevisible = false,
    xticksvisible = false, xticklabelsvisible = false,
    yticks = up_lim:step:top,
)
ax_low = Axis(
    fig[2, 2];
    common...,
    xlabel = LAKE, xlabelsize = 18,
    xticks = (xs, labels),
    yticks = 0:step:low_lim,
)
rowsize!(fig.layout, 1, Auto(up_span))
rowsize!(fig.layout, 2, Auto(low_span))
rowgap!(fig.layout, 1, 44)
linkxaxes!(ax_low, ax_up)
ylims!(ax_low, 0, low_lim)
ylims!(ax_up, up_lim, top)
xlims!(ax_low, 0.4, n + 0.6)
# Shared y label spans both parts
Label(fig[1:2, 1], SWANS; rotation = pi / 2, fontsize = 18, color = INK, tellheight = false)
colgap!(fig.layout, 1, 8)

bar_width = 0.62
for ax in (ax_low, ax_up)
    barplot!(ax, xs[has], v[has]; width = bar_width, color = IMPRINT_PALETTE[1], strokewidth = 0)
end

# Value labels at the top of each bar, in the part where the bar ends
low_idx = findall(has .& .!cut)
text!(ax_low, xs[low_idx], v[low_idx]; text = fmt.(v[low_idx]), align = (:center, :bottom),
      offset = (0, 5), fontsize = 18, color = INK)
cut_idx = findall(cut)
text!(ax_up, xs[cut_idx], v[cut_idx]; text = fmt.(v[cut_idx]), align = (:center, :bottom),
      offset = (0, 5), fontsize = 18, color = INK, font = :bold)

# Break marks: one slash at each cut end, on the axis line and across every cut bar
slash_pts = lift(ax_low.scene.viewport, ax_up.scene.viewport) do vl, vu
    pts = Point2f[]
    y_low_top = vl.origin[2] + vl.widths[2]
    y_up_bot = vu.origin[2]
    px(x) = vl.origin[1] + (x - 0.4) / (n + 0.2) * vl.widths[1]
    for y in (y_low_top, y_up_bot)
        x0 = vl.origin[1]
        push!(pts, Point2f(x0 - 9, y - 5), Point2f(x0 + 9, y + 5))
        for i in cut_idx
            half = bar_width / 2 / (n + 0.2) * vl.widths[1] + 5
            push!(pts, Point2f(px(xs[i]) - half, y - 5), Point2f(px(xs[i]) + half, y + 5))
        end
    end
    pts
end
overlay = Scene(fig.scene; viewport = fig.scene.viewport, clear = false)
campixel!(overlay)
linesegments!(overlay, slash_pts; color = INK, linewidth = 2.5)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
