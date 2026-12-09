# anyplot.ai
# facet-grid: Faceted Grid Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SPECIES_COL = "Species"            # role: col_facet
const SEX_COL = "Sex"                    # role: row_facet
const BILL_LENGTH = "Bill Length (mm)"   # role: x
const BILL_DEPTH = "Bill Depth (mm)"    # role: y

# Data: replace this block with your own table, for example df = CSV.read("penguins.csv", DataFrame)
# Synthetic penguin bill measurements, faceted by species (columns) and sex
# (rows), mirroring real Palmer Penguins sexual-dimorphism patterns.
Random.seed!(42)
n_per_facet = 150
length_mean = Dict("Adelie" => 38.8, "Chinstrap" => 48.8, "Gentoo" => 47.5)
length_sd = Dict("Adelie" => 2.7, "Chinstrap" => 3.3, "Gentoo" => 3.1)
depth_mean = Dict("Adelie" => 18.3, "Chinstrap" => 18.4, "Gentoo" => 15.0)
depth_sd = Dict("Adelie" => 1.2, "Chinstrap" => 1.1, "Gentoo" => 1.0)
length_sex_offset = 4.0  # males have longer bills on average
depth_sex_offset = 1.0   # males have deeper bills on average

species_col, sex_col = String[], String[]
lengths, depths = Float64[], Float64[]
for species in ["Adelie", "Chinstrap", "Gentoo"], sex in ["Female", "Male"]
    sign = sex == "Male" ? 1 : -1
    append!(species_col, fill(species, n_per_facet))
    append!(sex_col, fill(sex, n_per_facet))
    append!(lengths, length_mean[species] .+ sign * length_sex_offset / 2 .+
                     randn(n_per_facet) .* length_sd[species])
    append!(depths, depth_mean[species] .+ sign * depth_sex_offset / 2 .+
                    randn(n_per_facet) .* depth_sd[species])
end
df = DataFrame(
    SPECIES_COL => species_col, SEX_COL => sex_col,
    BILL_LENGTH => lengths, BILL_DEPTH => depths,
)

# Plot: reads only df and the constants above
species_levels = collect(skipmissing(unique(df[!, SPECIES_COL])))
sex_levels = collect(skipmissing(unique(df[!, SEX_COL])))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

n_cols = length(species_levels)
n_rows = length(sex_levels)
title_row = 1
strip_row = 2
first_ax_row = 3
xlabel_row = first_ax_row + n_rows
strip_col = n_cols + 1
ylabel_col = 0

Label(
    fig[title_row, 1:n_cols],
    "facet-grid · julia · makie · anyplot.ai";
    fontsize = 20, color = INK, tellwidth = false,
)

# Column strips: species
for (j, species) in enumerate(species_levels)
    Box(fig[strip_row, j]; color = ELEVATED_BG, strokewidth = 0)
    Label(fig[strip_row, j], species; fontsize = 15, color = INK, tellwidth = false)
end

axes = Matrix{Axis}(undef, n_rows, n_cols)

for (i, sex) in enumerate(sex_levels)
    row = first_ax_row + i - 1

    # Row strip: sex
    Box(fig[row, strip_col]; color = ELEVATED_BG, strokewidth = 0)
    Label(
        fig[row, strip_col], sex;
        fontsize = 15, color = INK, rotation = -pi / 2, tellheight = false,
    )

    for (j, species) in enumerate(species_levels)
        facet = dropmissing(
            df[isequal.(df[!, SPECIES_COL], species) .& isequal.(df[!, SEX_COL], sex), :],
            [BILL_LENGTH, BILL_DEPTH],
        )
        ax = Axis(
            fig[row, j];
            backgroundcolor  = PAGE_BG,
            xticklabelsize   = 13,
            yticklabelsize   = 13,
            xticklabelcolor  = INK_SOFT,
            yticklabelcolor  = INK_SOFT,
            xtickcolor       = INK_SOFT,
            ytickcolor       = INK_SOFT,
            leftspinecolor   = INK_SOFT,
            bottomspinecolor = INK_SOFT,
            topspinevisible  = false,
            rightspinevisible = false,
            xgridcolor       = RGBAf(INK.r, INK.g, INK.b, 0.12),
            ygridcolor       = RGBAf(INK.r, INK.g, INK.b, 0.12),
            xminorgridvisible = false,
            yminorgridvisible = false,
        )
        scatter!(
            ax, facet[!, BILL_LENGTH], facet[!, BILL_DEPTH];
            color = IMPRINT_PALETTE[1], markersize = 10, alpha = 0.6, strokewidth = 0,
        )
        text!(
            ax, 0.96, 0.96;
            text = "n=$(nrow(facet))", space = :relative,
            align = (:right, :top), fontsize = 11, color = INK_SOFT,
        )

        j != 1 && hideydecorations!(ax; grid = false)
        i != n_rows && hidexdecorations!(ax; grid = false)

        axes[i, j] = ax
    end
end

linkxaxes!(axes...)
linkyaxes!(axes...)

Label(
    fig[xlabel_row, 1:n_cols], BILL_LENGTH;
    fontsize = 14, color = INK, tellwidth = false,
)
Label(
    fig[first_ax_row:(first_ax_row + n_rows - 1), ylabel_col], BILL_DEPTH;
    fontsize = 14, color = INK, rotation = pi / 2, tellheight = false,
)

rowsize!(fig.layout, title_row, Relative(0.09))
rowsize!(fig.layout, strip_row, Relative(0.06))
rowsize!(fig.layout, xlabel_row, Relative(0.06))
colsize!(fig.layout, strip_col, Relative(0.05))
colsize!(fig.layout, ylabel_col, Relative(0.05))
colgap!(fig.layout, 8)
rowgap!(fig.layout, 8)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
