# anyplot.ai
# donut-basic: Basic Donut Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 81/100 | Updated: 2026-12-09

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
const LABEL_MIN_SHARE = 0.07  # slices narrower than this carry no label inside the ring
const OUTER_R = 1.0
const INNER_R = 0.50
const N_ARC   = 220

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

# Segment angles — start from top (−π/2), clockwise
angles_end   = cumsum(proportions) .* 2π .- π/2
angles_start = vcat(-π/2, angles_end[1:end-1])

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
limits!(ax, -1.35, 1.35, -1.35, 1.35)

# Annular segments as polygons
for i in 1:n
    θs = range(angles_start[i], angles_end[i]; length=N_ARC)
    ox = OUTER_R .* cos.(θs)
    oy = OUTER_R .* sin.(θs)
    ix = INNER_R .* cos.(reverse(θs))
    iy = INNER_R .* sin.(reverse(θs))
    pts = Point2f.(vcat(ox, ix), vcat(oy, iy))
    poly!(ax, pts; color=IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor=PAGE_BG, strokewidth=3.0)
end

# Percentage labels inside segments (skip very small slices)
dominant_i = argmax(proportions)
for i in 1:n
    proportions[i] < LABEL_MIN_SHARE && continue
    θ_mid = (angles_start[i] + angles_end[i]) / 2
    r_mid = (OUTER_R + INNER_R) / 2
    pct   = round(Int, proportions[i] * 100)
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
elems = [PolyElement(color=IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor=:transparent, strokewidth=0)
         for i in 1:n]
Legend(fig[1, 2], elems, categories;
       labelsize       = 14.0f0,
       labelcolor      = INK,
       framevisible    = false,
       framecolor      = INK_SOFT,
       backgroundcolor = ELEVATED_BG,
       patchsize       = (20.0f0, 16.0f0),
       rowgap          = 10,
       padding         = (12, 12, 12, 12))

colsize!(fig.layout, 1, Relative(0.72))
colgap!(fig.layout, 8)

save("plot-$(THEME).png", fig; px_per_unit=2)
