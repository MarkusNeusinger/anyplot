# anyplot.ai
# bland-altman-basic: Bland-Altman Agreement Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]
const BIAS_COLOR = INK  # neutral anchor: reference lines read as the chart's structural layer

# Columns: set these to your table's column names
const METHOD1 = "New automated cuff (mmHg)"       # role: method1
const METHOD2 = "Mercury reference device (mmHg)" # role: method2

# Data
# Paired systolic blood pressure readings (mmHg) from two sphygmomanometers
# on the same 90 subjects: a new automated cuff vs. a mercury reference device.
# Replace this block with your own table, for example df = CSV.read("pairs.csv", DataFrame)
Random.seed!(42)
n_subjects = 90
true_pressure = rand(105:180, n_subjects)
reference_device = true_pressure .+ randn(n_subjects) .* 3.0
new_device = true_pressure .+ 4.0 .+ randn(n_subjects) .* 4.5
df = DataFrame(METHOD1 => new_device, METHOD2 => reference_device)

# Plot
rows = dropmissing(df, [METHOD1, METHOD2])
mean_pair = (rows[!, METHOD1] .+ rows[!, METHOD2]) ./ 2
diff_pair = rows[!, METHOD1] .- rows[!, METHOD2]

bias = mean(diff_pair)
sd_diff = std(diff_pair)
upper_loa = bias + 1.96 * sd_diff
lower_loa = bias - 1.96 * sd_diff

x_min = minimum(mean_pair)
x_max = maximum(mean_pair)
x_pad = 0.04 * (x_max - x_min)
x_label_room = 0.22 * (x_max - x_min)  # empty strip right of the data for the value labels

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "bland-altman-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Mean of Two Devices (mmHg)",
    ylabel             = "Difference: New − Reference (mmHg)",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticks             = LinearTicks(7),
    yticks             = LinearTicks(7),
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)
xlims!(ax, x_min - x_pad, x_max + x_label_room)

scatter!(ax, mean_pair, diff_pair;
    color = BRAND, markersize = 14, strokewidth = 1, strokecolor = PAGE_BG,
    alpha = 0.65)

hlines!(ax, [bias]; color = BIAS_COLOR, linewidth = 2.5)
hlines!(ax, [upper_loa, lower_loa]; color = BIAS_COLOR, linewidth = 2, linestyle = :dash)

x_text = x_max + x_label_room
text!(ax, x_text, bias;
    text = "Bias = $(round(bias, digits = 1))",
    align = (:right, :bottom), fontsize = 13, color = BIAS_COLOR, offset = (-4, 4))
text!(ax, x_text, upper_loa;
    text = "+1.96 SD = $(round(upper_loa, digits = 1))",
    align = (:right, :bottom), fontsize = 13, color = BIAS_COLOR, offset = (-4, 4))
text!(ax, x_text, lower_loa;
    text = "−1.96 SD = $(round(lower_loa, digits = 1))",
    align = (:right, :top), fontsize = 13, color = BIAS_COLOR, offset = (-4, -4))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
