# anyplot.ai
# waterfall-basic: Basic Waterfall Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Printf

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND   = IMPRINT_PALETTE[1]  # Imprint palette position 1 — increases
const LOSS    = IMPRINT_PALETTE[5]  # Imprint semantic anchor for loss — decreases
const NEUTRAL = INK                 # theme-adaptive neutral — start/end totals

# Columns: set these to your table's column names
const STEP   = "Step"           # role: category
const AMOUNT = "Amount (\$M)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("bridge.csv", DataFrame)
# Quarterly profit bridge in $ millions; first row = start total, last row = end total.
changes = [12.4, 8.5, 4.3, -5.4, -3.1, -1.85]
df = DataFrame(
    STEP => ["Starting\nBalance", "Product\nSales", "Service\nRevenue",
             "Operating\nCosts", "Marketing\nSpend", "Taxes", "Net\nProfit"],
    AMOUNT => [changes; sum(changes)],
)

# Plot: reads only df and the constants above
categories = df[!, STEP]
deltas = coalesce.(df[!, AMOUNT], 0.0)
n = length(categories)
is_total = [i == 1 || i == n for i in 1:n]

running = cumsum(deltas)
running[n] = running[n - 1]  # the end total is the running total after the last change

bottoms = zeros(Float64, n)
tops = zeros(Float64, n)
bar_colors = Vector{typeof(BRAND)}(undef, n)
for i in 1:n
    if is_total[i]
        bottoms[i] = 0.0
        tops[i] = running[i]
        bar_colors[i] = NEUTRAL
    else
        lo, hi = extrema((running[i - 1], running[i]))
        bottoms[i] = lo
        tops[i] = hi
        bar_colors[i] = deltas[i] >= 0 ? BRAND : LOSS
    end
end

# --- Title (fontsize scaled to length — see plot-generator.md) ----------------
title_str = "Quarterly Profit Bridge · waterfall-basic · julia · makie · anyplot.ai"
title_fontsize = round(Int, 20 * min(1.0, 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fontsize,
    titlecolor         = INK,
    ylabel             = AMOUNT,
    ylabelsize         = 14,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = (1:n, categories),
    xticksvisible      = false,
)

bar_width = 0.62
barplot!(ax, 1:n, tops; fillto = bottoms, color = bar_colors, width = bar_width, strokewidth = 0)

# Connecting lines linking each bar's cumulative level to the next bar's start
half = bar_width / 2
for i in 1:(n - 1)
    level = running[i]
    lines!(ax, [i + half, i + 1 - half], [level, level];
        color = INK_SOFT, linewidth = 1.8, linestyle = :dot)
end

# The largest single decrease gets a bolder, slightly larger label to call
# out the focal point of the bridge.
decrease_idxs = findall(i -> !is_total[i] && deltas[i] < 0, 1:n)
biggest_idx = isempty(decrease_idxs) ? 0 : decrease_idxs[argmax(abs.(deltas[decrease_idxs]))]

# Running total labels — above the bar for increases/totals, below for decreases
label_offset = maximum(tops) * 0.035
for i in 1:n
    label = @sprintf("\$%.2fM", running[i])
    emphasize = i == biggest_idx
    lbl_fontsize = emphasize ? 17 : 15
    lbl_font = emphasize ? :bold : :regular
    if is_total[i] || deltas[i] >= 0
        text!(ax, i, tops[i] + label_offset; text = label,
            align = (:center, :bottom), color = INK, fontsize = lbl_fontsize, font = lbl_font)
    else
        text!(ax, i, bottoms[i] - label_offset; text = label,
            align = (:center, :top), color = INK, fontsize = lbl_fontsize, font = lbl_font)
    end
end

# Subtitle annotation summarizing the bridge's focal point, set in the axis's
# relative-space headroom above the tallest bar — a Makie `rich()` touch that
# mixes weight/color within a single text object to call out the two key figures.
subtitle_rich = if biggest_idx == 0
    rich("Net profit reaches ", rich(@sprintf("\$%.2fM", running[end]); color = BRAND, font = :bold))
else
    rich(
        "Net profit reaches ",
        rich(@sprintf("\$%.2fM", running[end]); color = BRAND, font = :bold),
        " despite a ",
        rich(@sprintf("\$%.2fM", abs(deltas[biggest_idx])); color = LOSS, font = :bold),
        " $(replace(categories[biggest_idx], "\n" => " ")) pullback — the bridge's largest single decrease",
    )
end
text!(ax, 0.5, 0.97; space = :relative, text = subtitle_rich,
    align = (:center, :top), fontsize = 13, color = INK_SOFT)

ylims!(ax, -maximum(tops) * 0.08, maximum(tops) * 1.18)

elements = [PolyElement(color = BRAND), PolyElement(color = LOSS), PolyElement(color = NEUTRAL)]
Legend(fig[1, 1], elements, ["Increase", "Decrease", "Total"];
    tellwidth = false, tellheight = false,
    halign = :left, valign = :top,
    orientation = :horizontal,
    framevisible = false,
    labelcolor = INK_SOFT,
    labelsize = 12,
    backgroundcolor = :transparent,
)

# --- Save -----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
