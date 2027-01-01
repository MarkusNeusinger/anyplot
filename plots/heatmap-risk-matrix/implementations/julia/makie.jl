# anyplot.ai
# heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-01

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

# Constants
# Flat zone colours, identical in both themes: green (Low), amber (Medium), ochre (High), red (Critical)
const ZONE_COLORS = [IMPRINT_PALETTE[1], ANYPLOT_AMBER, IMPRINT_PALETTE[4], IMPRINT_PALETTE[5]]
const RISK_CMAP   = cgrad(ZONE_COLORS, categorical = true)

# Text on the cells: dark ink on green, amber and ochre, cream on red (same in both themes)
const CELL_INK   = colorant"#1A1A17"
const CELL_CREAM = colorant"#FAF8F1"
const ZONE_TEXT  = [CELL_INK, CELL_INK, CELL_INK, CELL_CREAM]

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

# Zone index (1 = Low … 4 = Critical) of a score: the last zone whose range starts at or below it
zone_of(score) = findlast(z -> score >= z[2], ZONES)
zone_matrix = Float64[zone_of(s) - 0.5 for s in risk_matrix]  # band centres for the flat colormap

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

# Colorbar: four equal flat bands, each label at the middle of its band
zone_ticks = (
    [k - 0.5 for k in eachindex(ZONES)],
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
hm = heatmap!(ax, 1:n_lk, 1:n_imp, zone_matrix;
    colormap   = RISK_CMAP,
    colorrange = (0, length(ZONES)),
)

# Cell grid lines in the page colour
for k in 0.5:1.0:(max(n_lk, n_imp) + 0.5)
    hlines!(ax, k; color = PAGE_BG, linewidth = 3)
    vlines!(ax, k; color = PAGE_BG, linewidth = 3)
end

# Risk score annotation in each cell's top-left corner
for lk in 1:n_lk, imp in 1:n_imp
    text!(ax, lk - 0.44, imp + 0.44;
          text     = string(lk * imp),
          align    = (:left, :top),
          fontsize = 16,
          color    = ZONE_TEXT[zone_of(lk * imp)],
    )
end

# Category-shaped markers, the label attribute feeds the Legend below
for (c, cat) in enumerate(categories)
    idxs = findall(==(cat), df[!, CATEGORY])
    scatter!(ax, risk_x[idxs], risk_y[idxs];
        color       = CELL_CREAM,
        marker      = CATEGORY_MARKERS[mod1(c, length(CATEGORY_MARKERS))],
        markersize  = 20,
        strokecolor = CELL_INK,
        strokewidth = 1.8,
        label       = cat,
    )
end

# Risk item labels, coloured against the cell they sit in
for i in 1:nrow(df)
    text!(ax, risk_x[i], risk_y[i] + 0.14;
          text     = df[i, RISK],
          align    = (:center, :bottom),
          fontsize = 18,
          color    = ZONE_TEXT[zone_of(df[i, LIKELIHOOD] * df[i, IMPACT])],
    )
end

xlims!(ax, 0.5, n_lk + 0.5)
ylims!(ax, 0.5, n_imp + 0.5)

# Colorbar with zone labels at zone midpoints
Colorbar(fig[1, 2];
    colormap       = RISK_CMAP,
    limits         = (0, length(ZONES)),
    label         = "Risk Score  ($(LIKELIHOOD) × Impact)",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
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
    labelsize    = 12,
)

rowgap!(fig.layout, 1, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
