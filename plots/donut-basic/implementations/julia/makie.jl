# anyplot.ai
# donut-basic: Basic Donut Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per category in order
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const LABEL_MIN_SHARE = 0.07  # slices narrower than this get an outside label with a leader line
const OUTER_R = 1.0
const INNER_R = 0.50

# Columns: set these to your table's column names
const DEPARTMENT = "Department"             # role: category
const BUDGET     = "Budget (USD million)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("budget.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    DEPARTMENT => ["Software", "Hardware", "Research", "Testing", "Design", "Support"],
    BUDGET     => [1.632, 0.912, 1.008, 0.48, 0.48, 0.288],
)

# Plot: reads only df and the constants above
rows        = dropmissing(df, [DEPARTMENT, BUDGET])
categories  = string.(rows[!, DEPARTMENT])
values      = Float64.(rows[!, BUDGET])
n           = length(categories)
total       = sum(values)
proportions = values ./ total

# Segment angles — start from top (π/2), clockwise
angles_end   = π/2 .- (cumsum(proportions) .- proportions) .* 2π
angles_start = π/2 .- cumsum(proportions) .* 2π
seg_colors   = [IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for i in 1:n]

# Square canvas → 2400×2400 px (size × px_per_unit = 1200 × 2)
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "R&D Budget Allocation · donut-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    titlegap           = 10,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
)
hidespines!(ax)
hidedecorations!(ax)
limits!(ax, -1.2, 1.2, -1.2, 1.2)

# Ring: Makie's pie runs counter-clockwise from 3 o'clock, so draw the reversed
# order and rotate a quarter turn to read clockwise from 12 o'clock
ring = pie!(ax, reverse(values);
            color       = reverse(seg_colors),
            inner_radius = INNER_R,
            radius      = OUTER_R,
            strokecolor = PAGE_BG,
            strokewidth = 3)
rotate!(ring, π/2)

# Percentage labels: inside wide segments, outside with a leader line on narrow ones
dominant_i = argmax(proportions)
for i in 1:n
    θ_mid = (angles_start[i] + angles_end[i]) / 2
    pct   = round(Int, proportions[i] * 100)
    if proportions[i] < LABEL_MIN_SHARE
        lines!(ax, [Point2f(OUTER_R * cos(θ_mid), OUTER_R * sin(θ_mid)),
                    Point2f(1.12 * cos(θ_mid), 1.12 * sin(θ_mid))];
               color = INK_SOFT, linewidth = 2)
        text!(ax, "$(pct)%";
              position = Point2f(1.15 * cos(θ_mid), 1.15 * sin(θ_mid)),
              align    = (:right, :bottom),
              fontsize = 16,
              color    = INK)
        continue
    end
    r_mid = (OUTER_R + INNER_R) / 2
    is_dominant = (i == dominant_i)
    text!(ax, "$(pct)%";
          position = Point2f(r_mid * cos(θ_mid), r_mid * sin(θ_mid)),
          align    = (:center, :center),
          fontsize = is_dominant ? 20 : 16,
          font     = is_dominant ? :bold : :regular,
          color    = RGBf(1.0, 1.0, 1.0))
end

# Center annotation — total budget and label
text!(ax, "\$$(round(total; digits=1))M";
      position = Point2f(0.0, 0.12),
      align    = (:center, :center),
      fontsize = 24,
      color    = INK)
text!(ax, "Total Budget";
      position = Point2f(0.0, -0.14),
      align    = (:center, :center),
      fontsize = 13,
      color    = INK_SOFT)

# Legend
elems = [PolyElement(color=c, strokecolor=:transparent, strokewidth=0) for c in seg_colors]
Legend(fig[2, 1], elems, categories;
       labelsize       = 16.0f0,
       labelcolor      = INK,
       framevisible    = false,
       orientation     = :horizontal,
       patchsize       = (22.0f0, 18.0f0),
       colgap          = 24,
       padding         = (12, 12, 12, 12),
       tellheight      = true,
       tellwidth       = false)

rowsize!(fig.layout, 1, Relative(0.9))

save("plot-$(THEME).png", fig; px_per_unit=2)
