# anyplot.ai
# marimekko-basic: Basic Marimekko Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-24

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const WHITE_TEXT = colorant"#FFFDF6"
const DARK_TEXT  = colorant"#1A1A17"
# Text colour with enough contrast on each palette fill, by palette position
const TEXT_ON_FILL = [WHITE_TEXT, DARK_TEXT, WHITE_TEXT, DARK_TEXT, WHITE_TEXT, DARK_TEXT, WHITE_TEXT, DARK_TEXT]

# Columns: set these to your table's column names
const CHANNEL = "Channel"                # role: x_category
const OBJECTIVE = "Objective"            # role: y_category
const SPEND = "Ad spend (\$K)"           # role: value

# Data: replace this block with your own table, for example df = CSV.read("spend.csv", DataFrame)
df = DataFrame(
    CHANNEL => repeat(["Social", "Search", "Video", "Display", "Audio"]; outer = 3),
    OBJECTIVE => repeat(["Brand Awareness", "Performance", "Retention"]; inner = 5),
    SPEND => [150, 40, 190, 70, 30, 220, 260, 90, 50, 15, 80, 60, 30, 20, 5],
)

# Plot: reads only df and the constants above
x_categories = unique(df[!, CHANNEL])
y_categories = unique(df[!, OBJECTIVE])
n_x = length(x_categories)
n_y = length(y_categories)

# rows = y_categories (stack order, bottom to top), cols = x_categories
values = [
    sum(skipmissing(df[coalesce.((df[!, CHANNEL] .== x) .& (df[!, OBJECTIVE] .== y), false), SPEND]))
    for y in y_categories, x in x_categories
]
col_totals = vec(sum(values; dims = 1))
grand_total = sum(col_totals)

# Bar widths proportional to column totals, with a thin gap between bars.
gap = 0.015
usable_width = 1.0 - gap * (n_x - 1)
widths = col_totals ./ grand_total .* usable_width
x_starts = cumsum(widths .+ gap) .- widths .- gap

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "marimekko-basic · julia · makie · anyplot.ai",
    titlesize          = 29,
    titlecolor         = INK,
    xlabel             = "$(CHANNEL)  (bar width ∝ total ad spend)",
    ylabel             = "Share of $(CHANNEL) Spend",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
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
    xticksvisible      = false,
    ygridvisible       = true,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

ax.xticks = (x_starts .+ widths ./ 2, x_categories)
ax.yticks = (0:0.25:1, ["0%", "25%", "50%", "75%", "100%"])

xlims!(ax, -gap, 1 + gap)
ylims!(ax, 0, 1.06)

# Height of the column-total row above the 100% line
total_row_y = 1.03

# Label threshold: only annotate segments that are large enough to hold text.
label_threshold = 0.04 * grand_total

for i in 1:n_x
    y0 = 0.0
    for j in 1:n_y
        value = values[j, i]
        frac = value / col_totals[i]
        poly!(
            ax,
            Rect2f(x_starts[i], y0, widths[i], frac);
            color = IMPRINT_PALETTE[mod1(j, length(IMPRINT_PALETTE))],
            strokecolor = PAGE_BG,
            strokewidth = 3,
        )
        if value >= label_threshold
            text!(
                ax,
                x_starts[i] + widths[i] / 2,
                y0 + frac / 2;
                text = "\$$(round(Int, value))K",
                color = TEXT_ON_FILL[mod1(j, length(TEXT_ON_FILL))],
                fontsize = 15,
                align = (:center, :center),
            )
        end
        y0 += frac
    end
    # Column-total annotation above each bar, reinforcing "width = total".
    text!(
        ax,
        x_starts[i] + widths[i] / 2,
        total_row_y;
        text = "\$$(round(Int, col_totals[i]))K",
        color = INK_SOFT,
        fontsize = 13,
        align = (:center, :center),
    )
end

Legend(
    fig[1, 2],
    [PolyElement(color = IMPRINT_PALETTE[mod1(j, length(IMPRINT_PALETTE))]) for j in 1:n_y],
    y_categories,
    OBJECTIVE;
    framevisible = false,
    backgroundcolor = :transparent,
    labelcolor = INK,
    titlecolor = INK,
)

colsize!(fig.layout, 1, Relative(0.82))

save("plot-$(THEME).png", fig; px_per_unit = 2)
