# anyplot.ai
# scatter-matrix: Scatter Plot Matrix
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 89/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using RDatasets
using Random
using Statistics

# Theme tokens
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
GRID_COLOR  = RGBAf(INK.r, INK.g, INK.b, 0.15)

# Imprint palette
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const VARIABLES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: variable_
const SPECIES = "Species"  # role: group

# Data: replace this block with your own table, for example df = CSV.read("flowers.csv", DataFrame)
Random.seed!(42)
iris = dataset("datasets", "iris")
df = DataFrame(
    VARIABLES[1] => iris.SepalLength,
    VARIABLES[2] => iris.SepalWidth,
    VARIABLES[3] => iris.PetalLength,
    VARIABLES[4] => iris.PetalWidth,
    SPECIES => string.(iris.Species),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [VARIABLES; SPECIES])
n_vars = length(VARIABLES)
groups = unique(rows[!, SPECIES])
group_color(g) = IMPRINT_PALETTE[findfirst(==(g), groups)]
point_colors = group_color.(rows[!, SPECIES])

# Strongest correlated pair of variables, highlighted as the focal cell
cor_matrix = cor(Matrix(rows[!, VARIABLES]))
off_diag = [(i, j) for i in 1:n_vars for j in 1:n_vars if i != j]
best_row, best_col = off_diag[argmax([abs(cor_matrix[i, j]) for (i, j) in off_diag])]
best_r = cor_matrix[best_row, best_col]

title_str = "scatter-matrix · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[1, 1:(n_vars + 1)], title_str; fontsize = 22, color = INK, font = :bold)

axes = Matrix{Axis}(undef, n_vars, n_vars)

for row in 1:n_vars, col in 1:n_vars
    is_diag     = row == col
    is_focal    = !is_diag && (row, col) in ((best_row, best_col), (best_col, best_row))
    show_x      = row == n_vars
    # Left edge carries the variable names; row 1 starts with a diagonal cell, so its
    # scale is read from the right edge of that row instead.
    show_name   = col == 1
    show_y      = (col == 1 && !is_diag) || (row == 1 && col == n_vars)
    spine_color = is_focal ? IMPRINT_PALETTE[1] : INK_SOFT

    ax = Axis(
        fig[row + 1, col];
        backgroundcolor    = PAGE_BG,
        xlabel             = VARIABLES[col],
        ylabel             = VARIABLES[row],
        xlabelsize         = 15,
        ylabelsize         = 15,
        xlabelcolor        = INK,
        ylabelcolor        = INK,
        xlabelvisible      = show_x,
        ylabelvisible      = show_name,
        xticklabelsize     = 12,
        yticklabelsize     = 12,
        xticklabelcolor    = INK_SOFT,
        yticklabelcolor    = INK_SOFT,
        xticklabelsvisible = show_x,
        yticklabelsvisible = show_y,
        xticksvisible      = show_x,
        yticksvisible      = show_y,
        yaxisposition      = (row == 1 && col == n_vars) ? :right : :left,
        xticks             = LinearTicks(4),
        yticks             = LinearTicks(4),
        xtickcolor         = INK_SOFT,
        ytickcolor         = INK_SOFT,
        leftspinecolor     = spine_color,
        bottomspinecolor   = spine_color,
        topspinevisible    = is_focal,
        rightspinevisible  = is_focal,
        topspinecolor      = spine_color,
        rightspinecolor    = spine_color,
        spinewidth         = is_focal ? 2.5 : 1,
        xgridcolor         = GRID_COLOR,
        ygridcolor         = GRID_COLOR,
        xminorgridvisible  = false,
        yminorgridvisible  = false,
    )
    axes[row, col] = ax

    if is_diag
        for g in groups
            vals = rows[rows[!, SPECIES] .== g, VARIABLES[row]]
            density!(
                ax, vals;
                color       = (group_color(g), 0.35),
                strokecolor = group_color(g),
                strokewidth = 2,
            )
        end
    else
        scatter!(
            ax, rows[!, VARIABLES[col]], rows[!, VARIABLES[row]];
            color       = point_colors,
            alpha       = 0.6,
            markersize  = 7,
            strokewidth = 0,
        )
        if is_focal
            text!(
                ax, 0.05, 0.95;
                text     = "r = $(round(best_r, digits = 2))",
                space    = :relative,
                align    = (:left, :top),
                color    = IMPRINT_PALETTE[1],
                fontsize = 14,
                font     = :bold,
            )
        end
    end
end

# Shared ranges: one x range per column, one y range per row of scatter cells
for col in 1:n_vars
    linkxaxes!(axes[:, col]...)
end
for row in 1:n_vars
    linkyaxes!([axes[row, col] for col in 1:n_vars if col != row]...)
end

legend_elements = [MarkerElement(color = group_color(g), marker = :circle, markersize = 14) for g in groups]
Legend(
    fig[2:(n_vars + 1), n_vars + 1],
    legend_elements, groups, SPECIES;
    labelsize       = 14,
    titlesize       = 15,
    labelcolor      = INK,
    titlecolor      = INK,
    backgroundcolor = ELEVATED_BG,
    framevisible    = false,
)

colgap!(fig.layout, 8)
rowgap!(fig.layout, 8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
