# anyplot.ai
# bar-feature-importance: Feature Importance Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for marks (colored bars), stops per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const FEATURE    = "Feature"                # role: feature
const IMPORTANCE = "Relative importance"    # role: importance
const STD        = "Standard deviation"     # role: std

# Data: replace this block with your own table, for example df = CSV.read("importances.csv", DataFrame)
Random.seed!(42)
feature_names = [
    "Contract Type", "Tenure (Months)", "Monthly Charges", "Tech Support",
    "Total Charges", "Internet Service", "Online Security", "Payment Method",
    "Paperless Billing", "Device Protection", "Streaming TV", "Multiple Lines",
    "Senior Citizen", "Partner",
]
raw_importance = [0.184, 0.151, 0.132, 0.098, 0.087, 0.071, 0.062, 0.051,
                  0.042, 0.036, 0.029, 0.022, 0.019, 0.016]
share = raw_importance ./ sum(raw_importance)
df = DataFrame(
    FEATURE => feature_names,
    IMPORTANCE => share,
    STD => share .* (0.12 .+ 0.10 .* rand(length(share))),
)

# Plot: reads only df and the constants above
# Sort ascending so the highest importance lands at the top of the chart
rows = sort(dropmissing(df, [FEATURE, IMPORTANCE]), IMPORTANCE)
n_features = nrow(rows)
positions = 1:n_features
importance = rows[!, IMPORTANCE]
std_dev = coalesce.(rows[!, STD], 0.0)
crange = (minimum(importance), maximum(importance))
pct_format = xs -> [string(round(Int, x * 100), "%") for x in xs]

# Bolder outline on the top driver (highest importance, last row) as a callout
stroke_widths = [i == n_features ? 2.5 : 0.0 for i in positions]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bar-feature-importance · julia · makie · anyplot.ai",
    titlesize         = 24,
    titlecolor        = INK,
    xlabel            = IMPORTANCE,
    xlabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 13,
    yticklabelsize    = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xtickformat       = pct_format,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible      = false,
    yticks            = (positions, rows[!, FEATURE]),
)

barplot!(
    ax, positions, importance;
    direction   = :x,
    color       = importance,
    colormap    = ANYPLOT_SEQ_MARKS,
    colorrange  = crange,
    strokewidth = stroke_widths,
    strokecolor = INK,
)

# Page-colored under-stroke keeps the whisker visible over every bar fill
errorbars!(
    ax, importance, positions, std_dev;
    direction    = :x,
    color        = PAGE_BG,
    whiskerwidth = 12,
    linewidth    = 6,
)
errorbars!(
    ax, importance, positions, std_dev;
    direction    = :x,
    color        = INK,
    whiskerwidth = 12,
    linewidth    = 2.5,
)

text!(
    ax, importance .+ std_dev .+ 0.006, positions;
    text     = [string(round(v * 100, digits = 1), "%") for v in importance],
    align    = (:left, :center),
    color    = INK,
    fontsize = 14,
)

xlims!(ax, 0, maximum(importance .+ std_dev) * 1.15)

Colorbar(
    fig[1, 2];
    colormap       = ANYPLOT_SEQ_MARKS,
    colorrange     = crange,
    label          = "Importance",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    tickformat     = pct_format,
    width          = 18,
)
colsize!(fig.layout, 2, Fixed(90))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
