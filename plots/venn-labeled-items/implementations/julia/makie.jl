# anyplot.ai
# venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-25

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, one per circle in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants: the standard symmetric three-circle Venn layout (axis units)
const RADIUS  = 0.25
const CENTERS = [(0.50, 0.62), (0.325, 0.40), (0.675, 0.40)]   # top, bottom-left, bottom-right
# Anchor of each interior zone, keyed by membership in (first, second, third) circle
const ZONE_ANCHOR = Dict(
    (true, false, false) => (0.50, 0.78),
    (false, true, false) => (0.15, 0.40),
    (false, false, true) => (0.85, 0.40),
    (true, true, false)  => (0.38, 0.555),
    (true, false, true)  => (0.62, 0.555),
    (false, true, true)  => (0.50, 0.325),
    (true, true, true)   => (0.50, 0.48),
)
const LABEL_STEP = 0.05   # vertical gap between labels sharing a zone

# Columns: set these to your table's column names
const ITEM     = "Item"                       # role: item
const CIRCLE_A = "Goes Viral"                 # role: circle_a
const CIRCLE_B = "Actually Works"             # role: circle_b
const CIRCLE_C = "Still Around in 5 Years"    # role: circle_c

# Data: replace this block with your own table, for example df = CSV.read("items.csv", DataFrame)
df = DataFrame(
    ITEM => ["NFTs", "Metaverse", "Clubhouse", "PostgreSQL", "Nginx", "Bash",
             "Email", "Excel", "PDF", "ChatGPT", "Figma", "Agile", "The Cloud",
             "Git", "Docker", "JavaScript", "Google+", "Vine"],
    CIRCLE_A => Bool[1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 0, 0],
    CIRCLE_B => Bool[0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 1, 1, 1, 0, 0],
    CIRCLE_C => Bool[0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0],
)

# Plot: reads only df and the constants above
circles = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
subtitle_str = "Going viral is easy. Actually working is hard. Surviving is rarer still."
title_str = "Tech Taxonomy · venn-labeled-items · julia · makie · anyplot.ai"

# Greedy word wrap so a long category name stays beside its circle
function wrap_label(s, width)
    lines = String[]
    current = ""
    for word in split(s)
        if !isempty(current) && length(current) + 1 + length(word) > width
            push!(lines, current)
            current = String(word)
        else
            current = isempty(current) ? String(word) : current * " " * word
        end
    end
    push!(lines, current)
    return join(lines, "\n")
end

member = [Tuple(coalesce(df[i, c], false) for c in circles) for i in 1:nrow(df)]
zone_keys = unique(member)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = title_str,
    titlesize       = 20,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)

xlims!(ax, -0.20, 1.20)
ylims!(ax, -0.05, 1.05)
hidexdecorations!(ax)
hideydecorations!(ax)
hidespines!(ax)

# Three Venn circles: semi-transparent fill + coloured outline
θ = range(0, 2π, length = 201)
for (i, (cx, cy)) in enumerate(CENTERS)
    poly!(ax, Point2f.(cx .+ RADIUS .* cos.(θ), cy .+ RADIUS .* sin.(θ));
          color = (IMPRINT_PALETTE[i], 0.18), strokecolor = (IMPRINT_PALETTE[i], 0.90), strokewidth = 2.5)
end

# Category labels outside each circle, on its outer side
(ax_x, ax_y), (bx, by), (cx, cy) = CENTERS
text!(ax, ax_x, ax_y + RADIUS + 0.05;
      text = wrap_label(CIRCLE_A, 14), color = IMPRINT_PALETTE[1],
      align = (:center, :bottom), fontsize = 18)
text!(ax, bx - RADIUS * 0.80 - 0.07, by + 0.07;
      text = wrap_label(CIRCLE_B, 10), color = IMPRINT_PALETTE[2],
      align = (:right, :center), fontsize = 18)
text!(ax, cx + RADIUS * 0.80 + 0.07, cy + 0.07;
      text = wrap_label(CIRCLE_C, 10), color = IMPRINT_PALETTE[3],
      align = (:left, :center), fontsize = 18)

# Editorial subtitle below the title
text!(ax, 0.50, 0.98;
      text = subtitle_str, color = INK_SOFT,
      align = (:center, :center), fontsize = 14)

# Item labels: stacked around their zone's anchor; bigger type for more overlap
for key in zone_keys
    rows = findall(==(key), member)
    n = length(rows)
    overlap = count(key)
    if overlap == 0
        xs = n == 1 ? [0.50] : collect(range(0.15, 0.85, length = n))
        ys = fill(0.10, n)
    else
        ax0, ay0 = ZONE_ANCHOR[key]
        xs = fill(ax0, n)
        ys = [ay0 + ((n - 1) / 2 - k) * LABEL_STEP for k in 0:(n - 1)]
    end
    fs = overlap == 0 ? 13 : 13 + overlap
    color = overlap == 0 ? INK_MUTED : INK
    for (k, r) in enumerate(rows)
        text!(ax, xs[k], ys[k]; text = string(df[r, ITEM]), color = color,
              align = (:center, :center), fontsize = fs)
    end
end

# Separator for items outside every circle
if any(==((false, false, false)), member)
    text!(ax, 0.50, 0.035;
          text = "— already gone —", color = INK_MUTED,
          align = (:center, :center), fontsize = 13)
end

save("plot-$(THEME).png", fig; px_per_unit = 2)
