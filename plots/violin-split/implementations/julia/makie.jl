# anyplot.ai
# violin-split: Split Violin Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — theme-independent, first series always brand green
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const CROP = "Crop"                     # role: category
const REGIME = "Water regime"           # role: split_group
const YIELD = "Yield (tons per hectare)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("yields.csv", DataFrame)
Random.seed!(42)
# Crop yields under two irrigation regimes, compared across four crop types.
crops = ["Wheat", "Corn", "Soybean", "Rice"]
n_per_group = 220
irrigated_mean = [4.3, 6.1, 3.2, 6.6]
irrigated_std = [0.55, 0.75, 0.45, 0.85]
rainfed_mean = [2.7, 4.0, 2.2, 3.9]
rainfed_std = [0.70, 0.90, 0.55, 1.00]

crop_col = String[]
regime_col = String[]
yield_col = Float64[]
for i in eachindex(crops)
    append!(crop_col, fill(crops[i], n_per_group))
    append!(regime_col, fill("Irrigated", n_per_group))
    append!(yield_col, irrigated_mean[i] .+ irrigated_std[i] .* randn(n_per_group))

    append!(crop_col, fill(crops[i], n_per_group))
    append!(regime_col, fill("Rain-fed", n_per_group))
    if crops[i] == "Rice"
        # Rain-fed rice is drought-sensitive: a low mode in dry years and a high
        # mode in favorable-rainfall years.
        n_drought = round(Int, 0.35 * n_per_group)
        n_favorable = n_per_group - n_drought
        append!(yield_col, vcat(2.3 .+ 0.35 .* randn(n_drought), 4.6 .+ 0.55 .* randn(n_favorable)))
    else
        append!(yield_col, rainfed_mean[i] .+ rainfed_std[i] .* randn(n_per_group))
    end
end
df = DataFrame(CROP => crop_col, REGIME => regime_col, YIELD => yield_col)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CROP, REGIME, YIELD])
crop_names = unique(rows[!, CROP])
regimes = unique(rows[!, REGIME])
sides = [:left, :right]
x = [findfirst(==(c), crop_names) for c in rows[!, CROP]]
group = [findfirst(==(r), regimes) for r in rows[!, REGIME]]

# Median per crop and regime drives the callout (computed from the data shown).
medians = [median(rows[(x .== i) .& (group .== g), YIELD]) for i in eachindex(crop_names), g in eachindex(regimes)]
gains = medians[:, 1] .- medians[:, 2]
gain_idx = argmax(gains)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "violin-split · julia · makie · anyplot.ai",
    titlesize         = 28,
    titlecolor        = INK,
    xlabel            = CROP,
    ylabel            = YIELD,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = (eachindex(crop_names), crop_names),
)

for g in eachindex(regimes)
    sel = group .== g
    violin!(
        ax, x[sel], rows[sel, YIELD];
        side = sides[g],
        color = (IMPRINT_PALETTE[g], 0.85),
        strokewidth = 1.5,
        strokecolor = IMPRINT_PALETTE[g],
        width = 0.85,
        show_median = true,
        mediancolor = INK,
        datalimits = extrema, # end each half's KDE tail at its own data range
    )
end

# Storytelling callout: bracket the crop with the largest median gain, offset
# toward whichever neighboring gap has room so it does not clip at the axis edge.
callout_side = gain_idx <= length(crop_names) / 2 ? 1 : -1
bracket!(
    ax,
    gain_idx, medians[gain_idx, 1],
    gain_idx, medians[gain_idx, 2];
    text = "Largest irrigation gain: +$(round(gains[gain_idx], digits = 1)) t/ha ($(crop_names[gain_idx]))",
    offset = callout_side * 93,
    textoffset = 18,
    width = 12,
    orientation = :up,
    style = :square,
    color = INK_SOFT,
    textcolor = INK,
    fontsize = 13,
    rotation = 0,
    align = (callout_side > 0 ? :left : :right, :center),
)

legend_elements = [
    PolyElement(color = (IMPRINT_PALETTE[g], 0.85), strokecolor = IMPRINT_PALETTE[g], strokewidth = 1.5)
    for g in eachindex(regimes)
]
Legend(
    fig[1, 1], legend_elements, regimes;
    tellwidth = false, tellheight = false,
    halign = :left, valign = :top,
    framevisible = false, labelcolor = INK, labelsize = 14,
    margin = (20, 20, 20, 20),
)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
