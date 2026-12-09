# anyplot.ai
# violin-box: Violin Plot with Embedded Box Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID_COLOR  = RGBAf(INK.r, INK.g, INK.b, 0.15)

# Imprint palette — first series is ALWAYS brand green
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const CONDITION = "Stress Test Condition"  # role: group
const CORTISOL = "Cortisol Level (ng/mL)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("cortisol.csv", DataFrame)
Random.seed!(42)
# Salivary cortisol response (ng/mL) under three lab-controlled stress conditions
conditions = String[]
cortisol = Float64[]
for (name, mean_level, sd_level) in [("Control", 8.5, 1.8), ("Mild Stress", 12.0, 2.6), ("High Stress", 17.5, 3.4)]
    append!(conditions, fill(name, 152))
    append!(cortisol, mean_level .+ sd_level .* randn(150))
    # A couple of real physiological outliers per group (hyper- / non-responders)
    append!(cortisol, [mean_level + 4.2 * sd_level, mean_level - 3.4 * sd_level])
end
df = DataFrame(CONDITION => conditions, CORTISOL => cortisol)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CONDITION, CORTISOL])
groups = unique(rows[!, CONDITION])
group_index = [findfirst(==(g), groups) for g in rows[!, CONDITION]]
violin_colors = IMPRINT_PALETTE[group_index]

title_text = "Cortisol Response by Stress Condition · violin-box · julia · makie · anyplot.ai"

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title             = title_text,
    titlesize         = 21,
    titlecolor        = INK,
    xlabel            = CONDITION,
    ylabel            = CORTISOL,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticks            = (1:length(groups), groups),
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = GRID_COLOR,
    yminorgridvisible = false,
)

violin!(
    ax, group_index, rows[!, CORTISOL];
    color = violin_colors, strokecolor = INK, strokewidth = 1.5,
    width = 0.75, show_median = false, datalimits = extrema,
)
boxplot!(
    ax, group_index, rows[!, CORTISOL];
    width = 0.16, color = ELEVATED_BG, strokecolor = INK, strokewidth = 1.2,
    mediancolor = INK, medianlinewidth = 2.5,
    whiskercolor = INK, whiskerwidth = 0.5, whiskerlinewidth = 1.5,
    show_notch = true, notchwidth = 0.6,
    outliercolor = INK, outlierstrokecolor = PAGE_BG, outlierstrokewidth = 1.2,
    markersize = 10, show_outliers = true,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
