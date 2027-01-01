# anyplot.ai
# bifurcation-basic: Bifurcation Diagram for Dynamical Systems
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

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Period-doubling points of the logistic map (Notes: r ~ 3.0, 3.449, 3.544)
const BIF_R      = [3.0, 3.449, 3.544]
const BIF_LABELS = ["Period-2", "Period-4", "Period-8"]
const BIF_LEVEL  = [1.0, 1.0, 1.0]  # label height as a share of the largest state

# Columns: set these to your table's column names
const PARAMETER = "Growth rate  r"    # role: parameter
const STATE     = "Population  x"    # role: state

# Data: replace this block with your own table, for example df = CSV.read("orbits.csv", DataFrame)
Random.seed!(42)
n_r    = 2000
n_warm = 3000
n_keep = 200
r_pts  = Float64[]
x_pts  = Float64[]
sizehint!(r_pts, n_r * n_keep)
sizehint!(x_pts, n_r * n_keep)
for r in LinRange(2.5, 4.0, n_r)
    x = 0.5
    for _ in 1:n_warm
        x = r * x * (1.0 - x)
    end
    for _ in 1:n_keep
        x = r * x * (1.0 - x)
        push!(r_pts, r)
        push!(x_pts, x)
    end
end
df = DataFrame(PARAMETER => r_pts, STATE => x_pts)

# Plot: reads only df and the constants above
param = df[!, PARAMETER]
state = df[!, STATE]
top   = maximum(skipmissing(state))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "bifurcation-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = PARAMETER,
    ylabel            = STATE,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
)

# Density scatter: 2 px points at 40 % opacity for the 400,000-row sample;
# a table with far fewer rows gets larger, stronger points
boost    = clamp(sqrt(400_000 / length(param)), 1.0, 4.0)
pt_alpha = min(1.0, 0.4 * boost)
scatter!(ax, param, state;
    color       = (IMPRINT_PALETTE[1], pt_alpha),
    markersize  = 2.0 * boost,
    strokewidth = 0,
)

ylims!(ax, 0.0, top * 1.1)

# Bifurcation labels with thin marker lines
for (r_val, label, level) in zip(BIF_R, BIF_LABELS, BIF_LEVEL)
    vlines!(ax, [r_val];
        color     = (INK_SOFT, 0.5),
        linewidth = 1.0,
        linestyle = :dash,
    )
    text!(ax, label;
        position = (r_val, top * level),
        align    = (:left, :bottom),
        offset   = (5, 0),
        fontsize = 12,
        color    = INK_SOFT,
    )
end

save("plot-$(THEME).png", fig; px_per_unit = 2)
