# anyplot.ai
# pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-25

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ANYPLOT_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const DARK_INK = colorant"#1A1A17"
const LIGHT_INK = colorant"#F0EFE8"

# Imprint palette: pie slices in order, largest first; the merged slice takes the next position
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const N_BAR = 4                 # how many of the smallest categories move to the bar
const OTHER_LABEL = "Other"     # name of the merged slice
const EXPLODE = 0.06            # pull-out of the merged slice, in pie radii

# WCAG relative luminance and contrast ratio, for choosing the label ink on a fill
rel_lum(c) = (l = [v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055)^2.4 for v in (red(c), green(c), blue(c))];
              0.2126 * l[1] + 0.7152 * l[2] + 0.0722 * l[3])
contrast(a, b) = (max(rel_lum(a), rel_lum(b)) + 0.05) / (min(rel_lum(a), rel_lum(b)) + 0.05)
label_ink(fill) = contrast(fill, DARK_INK) >= contrast(fill, LIGHT_INK) ? DARK_INK : LIGHT_INK

# Columns: set these to your table's column names
const DEPARTMENT = "Department"                     # role: category
const SALES = "Annual sales (million USD)"          # role: value

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
df = DataFrame(
    DEPARTMENT => ["Fresh food", "Packaged grocery", "Beverages", "Household",
                   "Personal care", "Pet care", "Seasonal"],
    SALES => [18.4, 12.6, 7.1, 2.6, 2.0, 1.5, 0.9],
)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [DEPARTMENT, SALES]), SALES; rev = true)
names_sorted = string.(rows[!, DEPARTMENT])
values_sorted = Float64.(rows[!, SALES])
total = sum(values_sorted)
share = 100 .* values_sorted ./ total

# Split: the last N_BAR go to the bar; a tie with the last moved category moves too
cut = max(length(values_sorted) - N_BAR, 1)
while cut > 1 && values_sorted[cut] == values_sorted[cut + 1]
    global cut -= 1
end
pie_idx = 1:cut
bar_idx = (cut + 1):length(values_sorted)
merged_value = sum(values_sorted[bar_idx])
merged_share = 100 * merged_value / total
merged_angle = 2π * merged_value / total

# Colors: pie slices in palette order, merged slice the next position, bar shades from its hue
pie_colors = IMPRINT_PALETTE[mod1.(pie_idx, length(IMPRINT_PALETTE))]
merged_color = IMPRINT_PALETTE[mod1(length(pie_idx) + 1, length(IMPRINT_PALETTE))]
merged_lch = convert(LCHab, merged_color)
shade_l = length(bar_idx) == 1 ? [55.0] : range(36, 74; length = length(bar_idx))
bar_colors = [mapc(v -> clamp(v, 0, 1), convert(RGB, LCHab(l, merged_lch.c, merged_lch.h))) for l in shade_l]

# Pie drawn counterclockwise from the merged slice's lower edge: merged, then the pie slices
# from smallest to largest, so clockwise from that edge the largest comes first
order = vcat([0], reverse(collect(pie_idx)))
slice_values = [k == 0 ? merged_value : values_sorted[k] for k in order]
slice_colors = [k == 0 ? merged_color : pie_colors[k] for k in order]
slice_offsets = [k == 0 ? EXPLODE : 0.0 for k in order]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
title = "Supermarket Sales by Department · pie-breakout-bar · julia · makie · anyplot.ai"
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    subtitle = @sprintf("%s, total %.1f · the bar splits the %s slice at its own scale", SALES, total, OTHER_LABEL),
    subtitlesize = 15,
    subtitlecolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

pie!(ax, slice_values;
     color = slice_colors, offset = -merged_angle / 2, offset_radius = slice_offsets,
     radius = 1.0, strokecolor = PAGE_BG, strokewidth = 2.5)

# Pie labels: name and share of the whole inside each slice
start = -merged_angle / 2
for (k, v) in zip(order, slice_values)
    θ = 2π * v / total
    mid = start + θ / 2
    r = k == 0 ? 0.62 + EXPLODE : 0.62
    name = k == 0 ? OTHER_LABEL : names_sorted[k]
    pct = k == 0 ? merged_share : share[k]
    fill_c = k == 0 ? merged_color : pie_colors[k]
    text!(ax, r * cos(mid), r * sin(mid);
          text = @sprintf("%s\n%.1f%%", name, pct), align = (:center, :center),
          justification = :center, fontsize = 17, font = :bold, color = label_ink(fill_c))
    global start += θ
end

# Stacked bar: upright, centred on the pie's middle height, taller than the merged slice's chord
chord = 2 * sin(merged_angle / 2)
bar_h = min(2.0, max(1.7, 1.15 * chord))
bar_w = 0.62
bar_x0 = 1.65
seg_h = bar_h .* values_sorted[bar_idx] ./ merged_value
seg_top = bar_h / 2 .- vcat(0.0, cumsum(seg_h)[1:(end - 1)])
poly!(ax, [Rect2f(bar_x0, t - h, bar_w, h) for (t, h) in zip(seg_top, seg_h)];
      color = bar_colors, strokecolor = PAGE_BG, strokewidth = 2)

# Connector lines: from the merged slice's rim corners to the bar's near corners
corner_up = Point2f(EXPLODE + cos(merged_angle / 2), sin(merged_angle / 2))
corner_lo = Point2f(EXPLODE + cos(merged_angle / 2), -sin(merged_angle / 2))
linesegments!(ax, [corner_up, Point2f(bar_x0, bar_h / 2), corner_lo, Point2f(bar_x0, -bar_h / 2)];
              color = ANYPLOT_MUTED, linewidth = 1.8)

# Bar labels: inside a segment that has room, otherwise right of the bar with a short leader
min_inside = 0.15
outside_x = bar_x0 + bar_w + 0.12
min_gap = 0.075
last_y = Inf
for (j, k) in enumerate(bar_idx)
    yc = seg_top[j] - seg_h[j] / 2
    label = @sprintf("%s\n%.1f%%", names_sorted[k], share[k])
    if seg_h[j] >= min_inside
        text!(ax, bar_x0 + bar_w / 2, yc; text = label, align = (:center, :center),
              justification = :center, fontsize = 16, font = :bold, color = label_ink(bar_colors[j]))
    else
        ly = min(yc, last_y - min_gap)
        lines!(ax, [bar_x0 + bar_w + 0.02, outside_x - 0.03], [yc, ly]; color = INK_SOFT, linewidth = 1.2)
        text!(ax, outside_x, ly; text = replace(label, "\n" => " "), align = (:left, :center),
              fontsize = 16, color = INK)
        global last_y = ly
    end
end

# Right edge: room for outside labels only when a segment needs one
right_pad = any(seg_h .< min_inside) ? 1.0 : 0.12
xlims!(ax, -1.12, bar_x0 + bar_w + right_pad)
ylims!(ax, -1.08, 1.08)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
