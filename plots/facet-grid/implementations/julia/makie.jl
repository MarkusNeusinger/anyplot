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

# Imprint palette: position 1 is the single series colour
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const BILL_LENGTH = "Bill Length (mm)"  # role: x
const BILL_DEPTH = "Bill Depth (mm)"    # role: y
const SPECIES = "Species"               # role: col_facet
const SEX = "Sex"                       # role: row_facet

# Data: replace this block with your own table, for example df = CSV.read("penguins.csv", DataFrame)
# Synthetic penguin bill measurements by species and sex, mirroring the
# sexual-dimorphism pattern of the Palmer Penguins.
Random.seed!(42)
species_names = ["Adelie", "Chinstrap", "Gentoo"]
sex_names = ["Female", "Male"]
n_per_facet = 150
length_mean = Dict("Adelie" => 38.8, "Chinstrap" => 48.8, "Gentoo" => 47.5)
length_sd = Dict("Adelie" => 2.7, "Chinstrap" => 3.3, "Gentoo" => 3.1)
depth_mean = Dict("Adelie" => 18.3, "Chinstrap" => 18.4, "Gentoo" => 15.0)
depth_sd = Dict("Adelie" => 1.2, "Chinstrap" => 1.1, "Gentoo" => 1.0)
length_sex_offset = 4.0  # males have longer bills on average
depth_sex_offset = 1.0   # males have deeper bills on average

facets = [DataFrame(
    BILL_LENGTH => length_mean[sp] .+ (sx == "Male" ? 1 : -1) * length_sex_offset / 2 .+
                   randn(n_per_facet) .* length_sd[sp],
    BILL_DEPTH => depth_mean[sp] .+ (sx == "Male" ? 1 : -1) * depth_sex_offset / 2 .+
                  randn(n_per_facet) .* depth_sd[sp],
    SPECIES => sp, SEX => sx,
) for sp in species_names for sx in sex_names]
df = reduce(vcat, facets)

# Plot: reads only df and the constants above
species_levels = unique(df[!, SPECIES])
sex_levels = unique(df[!, SEX])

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
for (j, sp) in enumerate(species_levels)
    Box(fig[strip_row, j]; color = ELEVATED_BG, strokewidth = 0)
    Label(fig[strip_row, j], sp; fontsize = 15, color = INK, tellwidth = false)
end

axes = Matrix{Axis}(undef, n_rows, n_cols)

for (i, sx) in enumerate(sex_levels)
    row = first_ax_row + i - 1

    # Row strip: sex
    Box(fig[row, strip_col]; color = ELEVATED_BG, strokewidth = 0)
    Label(
        fig[row, strip_col], sx;
        fontsize = 15, color = INK, rotation = -pi / 2, tellheight = false,
    )

    for (j, sp) in enumerate(species_levels)
        facet = df[(df[!, SPECIES] .== sp) .& (df[!, SEX] .== sx), :]
        ax = Axis(
            fig[row, j];
            backgroundcolor   = PAGE_BG,
            xticklabelsize    = 13,
            yticklabelsize    = 13,
            xticklabelcolor   = INK_SOFT,
            yticklabelcolor   = INK_SOFT,
            xtickcolor        = INK_SOFT,
            ytickcolor        = INK_SOFT,
            leftspinecolor    = INK_SOFT,
            bottomspinecolor  = INK_SOFT,
            topspinevisible   = false,
            rightspinevisible = false,
            xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
            ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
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
