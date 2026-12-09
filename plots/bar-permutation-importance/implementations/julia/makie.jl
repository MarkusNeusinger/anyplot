# anyplot.ai
# bar-permutation-importance: Permutation Feature Importance Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential marks ramp (bars sit on the page), stops per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const FEATURE = "feature"                  # role: feature
const IMPORTANCE = "importance_mean"       # role: importance_mean
const IMPORTANCE_STD = "importance_std"    # role: importance_std

# Data: permutation importance for a churn-prediction gradient-boosting model
Random.seed!(42)
features = [
    "monthly_charges", "tenure_months", "contract_type", "total_charges",
    "num_support_tickets", "internet_service", "payment_method",
    "avg_data_usage_gb", "customer_age", "paperless_billing",
    "has_multiple_lines", "senior_citizen", "partner_status", "dependents_count",
]
importance_mean = [
    0.182, 0.146, 0.098, 0.081, 0.063, 0.047, 0.038,
    0.029, 0.021, 0.014, 0.009, 0.005, 0.002, -0.004,
]
importance_std = 0.10 .* abs.(importance_mean) .+ 0.004 .* rand(length(features))
df = DataFrame(
    FEATURE => features,
    IMPORTANCE => importance_mean,
    IMPORTANCE_STD => importance_std,
)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [FEATURE, IMPORTANCE, IMPORTANCE_STD]), IMPORTANCE; rev = true)
names = rows[!, FEATURE]
means = rows[!, IMPORTANCE]
stds = rows[!, IMPORTANCE_STD]
n = length(names)
y_positions = collect(n:-1:1)  # highest importance at the top
limits = extrema(means)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "bar-permutation-importance · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Decrease in Accuracy When Feature Is Shuffled",
    xlabelsize         = 14,
    xlabelcolor        = INK,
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
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible       = false,
    yticks             = (y_positions, names),
)

vlines!(ax, 0; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)

barplot!(
    ax, y_positions, means;
    direction = :x,
    color = means,
    colormap = ANYPLOT_SEQ_MARKS,
    colorrange = limits,
    strokewidth = 0,
)

# Page-coloured underlay keeps the whisker readable where it crosses a bar of any shade
errorbars!(
    ax, means, y_positions, stds;
    direction = :x,
    color = PAGE_BG,
    whiskerwidth = 10,
    linewidth = 4.5,
)
errorbars!(
    ax, means, y_positions, stds;
    direction = :x,
    color = INK_SOFT,
    whiskerwidth = 8,
    linewidth = 1.5,
)

Colorbar(
    fig[1, 2];
    limits = limits,
    colormap = ANYPLOT_SEQ_MARKS,
    label = "Importance",
    labelcolor = INK,
    labelsize = 12,
    ticklabelsize = 11,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
)
colsize!(fig.layout, 2, Relative(0.03))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
