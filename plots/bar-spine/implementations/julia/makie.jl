# anyplot.ai
# bar-spine: Spine Plot for Two-Variable Proportions
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette. Retained/churned is a good/bad pair the legend labels
# explicitly, so the semantic exception applies: the first fill category takes
# green (position 1) and the second the matte red anchor (position 5).
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const FILL_ORDER = [1, 5, 2, 3, 4, 6, 7, 8]

# Columns: set these to your table's column names
const TIER   = "Subscription tier"  # role: x_category
const STATUS = "Customer status"    # role: fill_category
const COUNT  = "Customers"          # role: count

# Data: replace this block with your own table, for example df = CSV.read("churn.csv", DataFrame)
# Customer churn by subscription tier: bar width = tier size (marginal
# count), segment heights = conditional retained/churned proportions.
df = DataFrame(
    TIER   => repeat(["Basic", "Standard", "Premium", "Enterprise"]; outer = 2),
    STATUS => repeat(["Retained", "Churned"]; inner = 4),
    COUNT  => [420, 650, 540, 310, 380, 250, 110, 40],
)

# Plot: reads only df and the constants above
tiers  = unique(df[!, TIER])
groups = unique(df[!, STATUS])
counts = [sum(skipmissing(df[isequal.(df[!, TIER], t) .& isequal.(df[!, STATUS], g), COUNT])) for t in tiers, g in groups]
tier_totals = vec(sum(counts; dims = 2))
fracs   = counts ./ tier_totals
edges   = vcat(0, cumsum(tier_totals))
lefts   = edges[1:end-1]
rights  = edges[2:end]
centers = (lefts .+ rights) ./ 2
group_colors = IMPRINT_PALETTE[FILL_ORDER[1:length(groups)]]

# Every fill category after the first carries a diagonal hatch on top of its
# fill, so the good/bad distinction survives red-green color-vision deficiency.
fills = [
    i == 1 ? group_colors[i] :
    Makie.Pattern('/'; linecolor = RGB(0.6 * group_colors[i].r, 0.6 * group_colors[i].g, 0.6 * group_colors[i].b),
                  backgroundcolor = group_colors[i], width = 2, tilesize = (14, 14))
    for i in eachindex(groups)
]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "SaaS Subscription Churn · bar-spine · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "$TIER  (bar width ∝ $(lowercase(COUNT)))",
    ylabel             = "Share of $COUNT",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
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
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = (centers, string.(tiers)),
    yticks             = (0:0.25:1, ["0%", "25%", "50%", "75%", "100%"]),
)
xlims!(ax, 0, edges[end])
ylims!(ax, 0, 1)

for i in eachindex(tiers)
    bottom = 0.0
    for j in eachindex(groups)
        h = fracs[i, j]
        poly!(ax, Rect2f(lefts[i], bottom, rights[i] - lefts[i], h);
              color = fills[j], strokecolor = PAGE_BG, strokewidth = 3)
        text!(ax, centers[i], bottom + h / 2;
              text = "$(round(Int, h * 100))%", align = (:center, :center),
              color = :white, fontsize = 15)
        bottom += h
    end
end

Legend(
    fig[1, 2],
    [PolyElement(color = fills[j]) for j in eachindex(groups)],
    string.(groups);
    labelcolor = INK_SOFT,
    framevisible = false,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
