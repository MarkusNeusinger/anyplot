# anyplot.ai
# mosaic-categorical: Mosaic Plot for Categorical Association Analysis
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Ordered satisfaction levels take steps of one ramp: matte red (bad pole), the
# theme's grey midpoint, brand green (good pole), per the style guide's
# "Ordered Categories".
const LEVEL_RAMP = cgrad([colorant"#AE3030", THEME == "light" ? colorant"#6B6A63" : colorant"#686762", colorant"#009E73"])

# Constants
const GAP = 0.02  # white space between tiles, as a share of the mosaic's side

# Columns: set these to your table's column names
const DEPARTMENT   = "Department"          # role: category_1
const SATISFACTION = "Satisfaction level"  # role: category_2
const RESPONDENTS  = "Respondents"         # role: frequency

# Data: replace this block with your own table, for example df = CSV.read("survey.csv", DataFrame)
Random.seed!(42)
departments = ["Engineering", "Sales", "Support", "Marketing"]
levels = ["Low", "Medium", "High"]
department_sizes = [220, 180, 150, 130]
satisfaction_shares = [
    0.10 0.35 0.55
    0.20 0.45 0.35
    0.35 0.40 0.25
    0.15 0.40 0.45
]
cell_departments = String[]
cell_levels = String[]
cell_counts = Int[]
for i in eachindex(departments), j in eachindex(levels)
    push!(cell_departments, departments[i])
    push!(cell_levels, levels[j])
    push!(cell_counts, round(Int, department_sizes[i] * satisfaction_shares[i, j] * (0.9 + 0.2 * rand())))
end
df = DataFrame(DEPARTMENT => cell_departments, SATISFACTION => cell_levels, RESPONDENTS => cell_counts)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DEPARTMENT, SATISFACTION, RESPONDENTS])
departments = unique(rows[!, DEPARTMENT])
levels = unique(rows[!, SATISFACTION])
n_rows = length(departments)
n_cols = length(levels)
counts = zeros(Float64, n_rows, n_cols)
for r in eachrow(rows)
    counts[findfirst(==(r[DEPARTMENT]), departments), findfirst(==(r[SATISFACTION]), levels)] += r[RESPONDENTS]
end
row_totals = vec(sum(counts; dims = 2))
total = sum(counts)

# Level colors: steps of the ramp in the data's order (a single level takes the good pole)
level_colors = [get(LEVEL_RAMP, n_cols == 1 ? 1.0 : (j - 1) / (n_cols - 1)) for j in 1:n_cols]

# Most notable cell: the department with the highest conditional share of the
# first (lowest) level, called out with a bolder tile outline.
notable_row = argmax(counts[:, 1] ./ row_totals)

# Mosaic geometry: column widths encode the marginal proportion of department,
# segment heights within a column the conditional proportion of level.
usable_width = 1.0 - GAP * (n_rows - 1)
usable_height = 1.0 - GAP * (n_cols - 1)
column_widths = row_totals ./ total .* usable_width
x_starts = zeros(n_rows)
for i in 2:n_rows
    x_starts[i] = x_starts[i - 1] + column_widths[i - 1] + GAP
end

# Tile labels: share within the department, rounded by largest remainder so the
# labels of one column add up to exactly 100%.
pct_labels = zeros(Int, n_rows, n_cols)
for i in 1:n_rows
    exact = counts[i, :] ./ row_totals[i] .* 100
    floors = floor.(Int, exact)
    short = 100 - sum(floors)
    bump = sortperm(exact .- floors; rev = true)[1:short]
    floors[bump] .+= 1
    pct_labels[i, :] = floors
end

fig = Figure(
    size           = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "mosaic-categorical · julia · makie · anyplot.ai",
    titlesize          = 26,
    titlecolor         = INK,
    xlabel             = DEPARTMENT,
    ylabel             = "Share within department (tile labels)",
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 18,
    ylabelsize         = 18,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 15,
    yticklabelsize     = 15,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
)

for i in 1:n_rows
    y_start = 0.0
    for j in 1:n_cols
        height = counts[i, j] / row_totals[i] * usable_height
        is_notable = i == notable_row && j == 1
        poly!(
            ax, Rect2f(x_starts[i], y_start, column_widths[i], height);
            color = level_colors[j],
            strokecolor = is_notable ? INK : PAGE_BG,
            strokewidth = is_notable ? 4 : 2,
        )

        if height > 0.05
            pct = pct_labels[i, j]
            label_ink = Gray(level_colors[j]).val > 0.45 ? colorant"#1A1A17" : colorant"#FFFFFF"
            text!(
                ax, x_starts[i] + column_widths[i] / 2, y_start + height / 2;
                text = "$(pct)%", color = label_ink, fontsize = 15, font = :bold,
                align = (:center, :center),
            )
        end

        y_start += height + GAP
    end
end

ax.xticks = (x_starts .+ column_widths ./ 2, departments)
ax.yticks = ([0.0], [""])
ax.yticksvisible = false
xlims!(ax, -0.02, 1.02)
ylims!(ax, -0.02, 1.02)

Legend(
    fig[1, 2], [PolyElement(color = c) for c in level_colors], levels, SATISFACTION;
    framevisible = false, labelcolor = INK, titlecolor = INK, tellheight = false,
    labelsize = 16, titlesize = 17,
)
colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
