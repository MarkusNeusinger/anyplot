# anyplot.ai
# shap-waterfall: SHAP Waterfall Plot for Feature Attribution
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Printf

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette semantic anchors: matte red for positive push, blue for negative
const POSITIVE_COLOR = colorant"#AE3030"
const NEGATIVE_COLOR = colorant"#4467A3"

# Columns: set these to your table's column names
const FEATURE = "Feature"            # role: feature
const SHAP_VALUE = "SHAP value (%)"  # role: shap_value
const BASE_VALUE = "Base value (%)"  # role: base_value
const FINAL_VALUE = "Prediction (%)" # role: final_value

# Data: replace this block with your own table, for example df = CSV.read("shap.csv", DataFrame)
# Credit scoring model explaining a single loan applicant's predicted default probability.
df = DataFrame(
    FEATURE => [
        "Debt-to-Income Ratio", "Credit Utilization", "Recent Missed Payments",
        "Income Stability", "Credit History Length", "Age", "Number of Open Accounts",
        "Employment Length", "Loan-to-Value Ratio", "Number of Credit Inquiries",
    ],
    SHAP_VALUE => [7.2, 5.1, 4.3, -3.8, -3.1, -2.4, 1.8, -1.5, 1.2, 0.9],
    BASE_VALUE => fill(18.4, 10),
    FINAL_VALUE => fill(28.1, 10),
)

# Plot: reads only df and the constants above
# Features ranked by descending absolute SHAP magnitude, largest at the top
df = df[sortperm(abs.(coalesce.(df[!, SHAP_VALUE], 0.0)); rev = true), :]
features = df[!, FEATURE]
shap_values = coalesce.(df[!, SHAP_VALUE], 0.0)
n = length(features)

base_value = df[1, BASE_VALUE]
ends = base_value .+ cumsum(shap_values)
starts = ends .- shap_values
final_value = df[1, FINAL_VALUE]

positions = collect(n:-1:1)
bar_colors = [v >= 0 ? POSITIVE_COLOR : NEGATIVE_COLOR for v in shap_values]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

lo = minimum(vcat(starts, ends, [base_value])) - 5.0
hi = maximum(vcat(starts, ends, [final_value])) + 5.0

ax = Axis(
    fig[1, 1];
    title              = "shap-waterfall · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Predicted Default Probability (%)",
    xlabelsize         = 14,
    xlabelcolor        = INK,
    xticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    yticks             = (1:n, reverse(features)),
    yticklabelsize     = 13,
    yticklabelcolor    = INK_SOFT,
    ylabel             = FEATURE,
    ylabelsize         = 14,
    ylabelcolor        = INK,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = true,
    ygridvisible       = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

xlims!(ax, lo, hi)
ylims!(ax, 0.2, n + 1.6)

# Dotted connector lines between consecutive cumulative segments
for i in 1:(n - 1)
    lines!(
        ax,
        [ends[i], ends[i]],
        [positions[i], positions[i + 1]];
        color = INK_SOFT,
        linestyle = :dot,
        linewidth = 1.5,
    )
end

# Base value and final prediction reference lines, stopped well below the
# label row so the dashed lines and markers never touch their own text.
line_top = n + 0.35
lines!(ax, [base_value, base_value], [0.2, line_top]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
lines!(ax, [final_value, final_value], [0.2, line_top]; color = INK, linestyle = :dash, linewidth = 1.5)
scatter!(ax, [base_value], [line_top]; marker = :utriangle, markersize = 10, color = INK_SOFT)
scatter!(ax, [final_value], [line_top]; marker = :utriangle, markersize = 10, color = INK)

text!(
    ax, base_value, n + 0.75;
    text = @sprintf("Base value: %.1f%%", base_value),
    color = INK_SOFT, fontsize = 13, align = (:center, :bottom),
)
text!(
    ax, final_value, n + 0.75;
    text = @sprintf("Prediction: %.1f%%", final_value),
    color = INK, fontsize = 13, align = (:center, :bottom), font = :bold,
)

# Waterfall bars (horizontal, floating from cumulative start to cumulative end)
barplot!(
    ax,
    positions,
    ends;
    fillto = starts,
    direction = :x,
    color = bar_colors,
    width = 0.62,
    strokewidth = 0,
)

# Numeric SHAP value labels beside each bar
for i in 1:n
    label = @sprintf("%+.1f", shap_values[i])
    right_side = shap_values[i] >= 0
    # Flip to the bar's other end when the label would sit on the prediction line
    label_width = 1.7
    x_right = (right_side ? ends[i] : starts[i]) + 0.5
    x_left = (right_side ? starts[i] : ends[i]) - 0.5
    crosses = right_side ? (x_right < final_value < x_right + label_width) :
                           (x_left - label_width < final_value < x_left)
    on_right = crosses ? !right_side : right_side
    x_offset = on_right ? x_right : x_left
    text_align = on_right ? (:left, :center) : (:right, :center)
    text!(
        ax, x_offset, positions[i];
        text = label, color = INK, fontsize = 13, align = text_align,
    )
end

# Legend explaining bar color semantics
legend_elems = [PolyElement(color = POSITIVE_COLOR), PolyElement(color = NEGATIVE_COLOR)]
legend_labels = ["Increases prediction", "Decreases prediction"]
Legend(
    fig[2, 1], legend_elems, legend_labels;
    orientation = :horizontal, framevisible = false,
    labelcolor = INK, labelsize = 13, backgroundcolor = PAGE_BG,
)

rowsize!(fig.layout, 1, Relative(0.92))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
