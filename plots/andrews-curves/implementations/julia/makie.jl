# anyplot.ai
# andrews-curves: Andrews Curves for Multivariate Data
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using RDatasets
using DataFrames
using Statistics
using Random

# Theme tokens
THEME = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
CYL = "Cylinders"      # role: category
MPG = "MPG"            # role: variable_1
DISP = "Disp"          # role: variable_2
HP = "HP"              # role: variable_3
WT = "WT"              # role: variable_4
QSEC = "QSec"          # role: variable_5
FEATURES = [MPG, DISP, HP, WT, QSEC]

# Data: Motor Trend car specs, five measurements per car, grouped by cylinder count
Random.seed!(42)
cars = RDatasets.dataset("datasets", "mtcars")
df = DataFrame(
    CYL => Int.(cars.Cyl),
    MPG => Float64.(cars.MPG),
    DISP => Float64.(cars.Disp),
    HP => Float64.(cars.HP),
    WT => Float64.(cars.WT),
    QSEC => Float64.(cars.QSec),
)

# Plot: reads only df and the constants above
X = Matrix{Float64}(coalesce.(df[:, FEATURES], NaN))
X_scaled = (X .- mean(X; dims = 1)) ./ std(X; dims = 1)

groups = sort(unique(df[!, CYL]))
group_idx = [findfirst(==(c), groups) for c in df[!, CYL]]

# f(t) = x1/sqrt(2) + x2*sin(t) + x3*cos(t) + x4*sin(2t) + x5*cos(2t) + ...
t = collect(range(-pi, pi; length = 400))
basis = zeros(length(t), length(FEATURES))
basis[:, 1] .= 1 / sqrt(2)
for j in 2:length(FEATURES)
    freq = ceil(Int, (j - 1) / 2)
    basis[:, j] = isodd(j - 1) ? sin.(freq .* t) : cos.(freq .* t)
end
curves = X_scaled * basis'

# The car farthest from the centroid gives the most distinct curve
distances = vec(sqrt.(sum(X_scaled .^ 2; dims = 2)))
outlier_idx = argmax(distances)
peak = argmax(abs.(curves[outlier_idx, :]))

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
    xticks = ([-pi, -pi / 2, 0, pi / 2, pi], ["-π", "-π/2", "0", "π/2", "π"]),
)

for i in 1:size(curves, 1)
    i == outlier_idx && continue
    lines!(ax, t, curves[i, :]; color = (IMPRINT_PALETTE[mod1(group_idx[i], length(IMPRINT_PALETTE))], 0.4), linewidth = 3.0)
end

# Outlier last, with an ink outline underneath so it stands apart from the bundle
lines!(ax, t, curves[outlier_idx, :]; color = INK, linewidth = 7.0)
lines!(ax, t, curves[outlier_idx, :]; color = IMPRINT_PALETTE[group_idx[outlier_idx]], linewidth = 4.0)
text!(
    ax, t[peak], curves[outlier_idx, peak];
    text = "Outlier: car #$(outlier_idx)",
    color = INK,
    fontsize = 14,
    align = (:center, :top),
    offset = (0, -14),
)

# Legend proxies, one line per cylinder class
for (i, g) in enumerate(groups)
    lines!(ax, [NaN], [NaN]; color = IMPRINT_PALETTE[i], linewidth = 4, label = "$(g)-cylinder")
end
axislegend(
    ax, CYL;
    position = :rt,
    backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT,
    labelcolor = INK_SOFT,
    titlecolor = INK_SOFT,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
