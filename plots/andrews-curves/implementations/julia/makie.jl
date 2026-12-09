# anyplot.ai
# andrews-curves: Andrews Curves for Multivariate Data
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using RDatasets
using DataFrames
using Statistics
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const VARIABLES = ["MPG", "Disp", "HP", "WT", "QSec"]  # role: variable_
const CYLINDERS = "Cyl"                                # role: category

# Data: replace this block with your own table, for example df = CSV.read("cars.csv", DataFrame)
Random.seed!(42)
cars = RDatasets.dataset("datasets", "mtcars")
df = DataFrame(vcat([CYLINDERS => cars[!, CYLINDERS]], [v => cars[!, v] for v in VARIABLES]))

# Plot: reads only df and the constants above
# Normalize each variable to unit scale so no single measurement dominates
# (rows with a missing cell cannot form a curve and are left out)
rows = dropmissing(df, VARIABLES)
X = Matrix{Float64}(rows[:, VARIABLES])
X_scaled = (X .- mean(X; dims = 1)) ./ std(X; dims = 1)

# Andrews transform: f(t) = x1/sqrt(2) + x2*sin(t) + x3*cos(t) + x4*sin(2t) + x5*cos(2t) + ...
t = collect(range(-pi, pi; length = 200))
basis = zeros(length(t), length(VARIABLES))
basis[:, 1] .= 1 / sqrt(2)
for j in 2:length(VARIABLES)
    freq = ceil(Int, (j - 1) / 2)
    basis[:, j] = isodd(j - 1) ? sin.(freq .* t) : cos.(freq .* t)
end
curves = X_scaled * basis'  # (n_rows, length(t))

groups = sort(unique(rows[!, CYLINDERS]))
group_idx = [findfirst(==(g), groups) for g in rows[!, CYLINDERS]]

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "andrews-curves · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = "t (radians)",
    ylabel = "f(t)",
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks = (
        [-pi, -pi / 2, 0, pi / 2, pi],
        ["-π", "-π/2", "0", "π/2", "π"],
    ),
)

for i in 1:size(curves, 1)
    lines!(
        ax, t, curves[i, :];
        color = IMPRINT_PALETTE[group_idx[i]],
        linewidth = 3.0,
        alpha = 0.4,
    )
end

# Legend proxies — one representative line per group
for (idx, g) in enumerate(groups)
    lines!(ax, [NaN], [NaN]; color = IMPRINT_PALETTE[idx], linewidth = 4, label = "$(g)-cylinder")
end
axislegend(
    ax, "Cylinders";
    position = :rt,
    backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT,
    labelcolor = INK_SOFT,
    titlecolor = INK_SOFT,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
