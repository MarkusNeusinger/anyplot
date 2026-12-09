# anyplot.ai
# heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # caution, outside the categorical pool

# The cell colours are the same in both themes, so text on them picks from the two page inks
const DARK_INK  = colorant"#1A1A17"
const LIGHT_INK = colorant"#F0EFE8"

# Constants
# Risk colormap (Imprint): green (Low) → amber (caution) → matte red (Critical)
const RISK_CMAP = cgrad([IMPRINT_PALETTE[1], ANYPLOT_AMBER, IMPRINT_PALETTE[5]], [0.0, 0.16, 1.0])

# Ordered rating scales, lowest to highest
const LIKELIHOOD_LABELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]
const IMPACT_LABELS     = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]

# Risk zones of the ISO 31000 convention: label and score range
const ZONES = [("Low", 1, 4), ("Medium", 5, 9), ("High", 10, 16), ("Critical", 20, 25)]

# Secondary colour-vision cue: one marker shape per category, in order of appearance
const CATEGORY_MARKERS = [:circle, :diamond, :utriangle, :rect]

# Columns: set these to your table's column names
const RISK       = "Risk"                  # role: risk_name
const LIKELIHOOD = "Likelihood"            # role: likelihood
const IMPACT     = "Consequence / Impact"  # role: impact
const CATEGORY   = "Category"              # role: category

# Data: replace this block with your own table, for example df = CSV.read("risks.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    RISK       => ["Data Breach", "Budget Overrun", "Scope Creep", "Vendor Failure", "System Outage", "Staff Turnover",
                   "Compliance", "HW Fault", "Market Shift", "Cyber Attack", "Proc. Delay", "Reg. Change"],
    LIKELIHOOD => [2, 4, 4, 2, 3, 4, 1, 3, 3, 5, 5, 2],
    IMPACT     => [5, 4, 3, 4, 5, 2, 5, 3, 4, 5, 3, 3],
    CATEGORY   => ["Technical", "Financial", "Operational", "Financial", "Technical", "Operational",
                   "Regulatory", "Technical", "Financial", "Technical", "Operational", "Regulatory"],
)

# Plot: reads only df and the constants above
n_lk  = length(LIKELIHOOD_LABELS)
n_imp = length(IMPACT_LABELS)
risk_matrix = Float64[i * j for i in 1:n_lk, j in 1:n_imp]  # score = likelihood × impact

# Jitter: items that share a cell sit on a small circle around the cell centre
risk_x = float.(df[!, LIKELIHOOD])
risk_y = float.(df[!, IMPACT])
for cell in unique(zip(df[!, LIKELIHOOD], df[!, IMPACT]))
    idxs = findall(i -> isequal((df[i, LIKELIHOOD], df[i, IMPACT]), cell), 1:nrow(df))
    length(idxs) == 1 && continue
    for (k, i) in enumerate(idxs)
        θ = 2π * (k - 1) / length(idxs) - π / 2
        risk_x[i] += 0.2 * cos(θ)
        risk_y[i] += 0.2 * sin(θ)
    end
end

categories = unique(df[!, CATEGORY])

# Text on a cell takes the ink (dark or cream) with the higher contrast against that cell's fill
rel_luminance(c) = (l = [c.r, c.g, c.b]; l = ifelse.(l .<= 0.03928, l ./ 12.92, ((l .+ 0.055) ./ 1.055) .^ 2.4);
                    0.2126 * l[1] + 0.7152 * l[2] + 0.0722 * l[3])
function cell_ink(score)
    L = rel_luminance(RGB(get(RISK_CMAP, (score - 1) / (n_lk * n_imp - 1))))
    contrast(ink) = (max(L, rel_luminance(ink)) + 0.05) / (min(L, rel_luminance(ink)) + 0.05)
    return contrast(DARK_INK) >= contrast(LIGHT_INK) ? DARK_INK : LIGHT_INK
end

# Colorbar ticks at the middle of each zone's score range
zone_ticks = (
    [(lo + hi) / 2 for (_, lo, hi) in ZONES],
    ["$name ($(lo)–$(hi))" for (name, lo, hi) in ZONES],
)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "heatmap-risk-matrix · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    xlabel             = LIKELIHOOD,
    ylabel             = IMPACT,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = true,
    rightspinevisible  = true,
    leftspinevisible   = true,
    bottomspinevisible = true,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    topspinecolor      = INK_SOFT,
    rightspinecolor    = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    xticks             = (1:n_lk, LIKELIHOOD_LABELS),
    yticks             = (1:n_imp, IMPACT_LABELS),
)

# Background heatmap
hm = heatmap!(ax, 1:n_lk, 1:n_imp, risk_matrix;
    colormap   = RISK_CMAP,
    colorrange = (minimum(risk_matrix), maximum(risk_matrix)),
)

# Cell grid lines
for k in 0.5:1.0:(max(n_lk, n_imp) + 0.5)
    hlines!(ax, k; color = (INK_SOFT, 0.6), linewidth = 1.2)
    vlines!(ax, k; color = (INK_SOFT, 0.6), linewidth = 1.2)
end

# Risk score annotation in each cell
for lk in 1:n_lk, imp in 1:n_imp
    text!(ax, lk - 0.4, imp + 0.38;
          text     = string(lk * imp),
          align    = (:left, :top),
          fontsize = 9,
          color    = cell_ink(lk * imp),
    )
end

# Category-shaped markers, the label attribute feeds the Legend below
for (c, cat) in enumerate(categories)
    idxs = findall(==(cat), df[!, CATEGORY])
    scatter!(ax, risk_x[idxs], risk_y[idxs];
        color       = ELEVATED_BG,
        marker      = CATEGORY_MARKERS[mod1(c, length(CATEGORY_MARKERS))],
        markersize  = 20,
        strokecolor = INK,
        strokewidth = 1.8,
        label       = cat,
    )
end

# Risk item labels
for i in 1:nrow(df)
    text!(ax, risk_x[i], risk_y[i] + 0.22;
          text     = df[i, RISK],
          align    = (:center, :bottom),
          fontsize = 11,
          color    = cell_ink(df[i, LIKELIHOOD] * df[i, IMPACT]),
    )
end

xlims!(ax, 0.5, n_lk + 0.5)
ylims!(ax, 0.5, n_imp + 0.5)

# Colorbar with zone labels at zone midpoints
Colorbar(fig[1, 2], hm;
    label          = "Risk Score  ($(LIKELIHOOD) × Impact)",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 11,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    ticks          = zone_ticks,
    width          = 22,
)

# Category legend in a dedicated row below the heatmap
Legend(fig[2, 1:2], ax;
    orientation  = :horizontal,
    tellwidth    = false,
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 11,
)

rowgap!(fig.layout, 1, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
