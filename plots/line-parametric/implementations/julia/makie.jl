# anyplot.ai
# line-parametric: Parametric Curve Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint continuous ramp for colored lines (marks stops) — encodes direction of t
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const PARAM = "t"            # role: t
const X_COORD = "x(t)"       # role: x
const Y_COORD = "y(t)"       # role: y

# Data: replace this block with your own table, for example df = CSV.read("curves.csv", DataFrame)
n = 1000
t_liss = collect(range(0.0, 2π; length = n))
t_spiral = collect(range(0.0, 4π; length = n))
df = DataFrame(
    PARAM => vcat(t_liss, t_spiral),
    X_COORD => vcat(sin.(3 .* t_liss), t_spiral .* cos.(t_spiral)),
    Y_COORD => vcat(sin.(2 .* t_liss), t_spiral .* sin.(t_spiral)),
)

# Plot
# Each curve is one run of rising t; t restarting marks the next curve
all_t = coalesce.(df[!, PARAM], NaN)
curve_id = 1 .+ cumsum(vcat(false, diff(all_t) .< 0))
curves = unique(curve_id)
# Label of a t value: a multiple of π as "kπ", anything else as a plain number
function t_label(v)
    k = v / π
    isapprox(k, 0; atol = 1e-9) && return "t = 0"
    isapprox(k, round(k); atol = 1e-9) || return "t = $(round(v; digits = 2))"
    k = round(Int, k)
    return k == 1 ? "t = π" : "t = $(k)π"
end
curve_titles = ["Lissajous Figure · sin(3t), sin(2t)", "Archimedean Spiral · t·cos(t), t·sin(t)"]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1:(length(curves) + 1)],
    "line-parametric · julia · makie · anyplot.ai";
    fontsize = 24,
    color    = INK,
    font     = :bold,
    padding  = (0, 0, 12, 0),
)

grid_color  = RGBAf(INK.r, INK.g, INK.b, 0.12f0)
spine_color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.35f0)

for (i, curve) in enumerate(curves)
    rows = dropmissing(df[curve_id .== curve, :], [PARAM, X_COORD, Y_COORD])
    t = rows[!, PARAM]
    x = rows[!, X_COORD]
    y = rows[!, Y_COORD]
    t_norm = (t .- minimum(t)) ./ max(maximum(t) - minimum(t), eps())

    ax = Axis(
        fig[2, i];
        title             = get(curve_titles, i, "Curve $(i)"),
        titlesize         = 18,
        titlecolor        = INK,
        titlefont         = :regular,
        xlabel            = X_COORD,
        ylabel            = Y_COORD,
        xlabelsize        = 15,
        ylabelsize        = 15,
        xlabelcolor       = INK,
        ylabelcolor       = INK,
        xticklabelsize    = 12,
        yticklabelsize    = 12,
        xticklabelcolor   = INK_SOFT,
        yticklabelcolor   = INK_SOFT,
        xtickcolor        = INK_SOFT,
        ytickcolor        = INK_SOFT,
        backgroundcolor   = PAGE_BG,
        topspinevisible   = false,
        rightspinevisible = false,
        leftspinecolor    = spine_color,
        bottomspinecolor  = spine_color,
        xgridcolor        = grid_color,
        ygridcolor        = grid_color,
        aspect            = DataAspect(),
    )

    lines!(ax, x, y; color = t_norm, colormap = ANYPLOT_SEQ_MARKS, linewidth = 2.5)

    # Start marker on the true first point
    scatter!(ax, [x[1]], [y[1]];
        marker      = :circle,
        markersize  = 14,
        color       = ANYPLOT_SEQ_MARKS[0.0],
        strokecolor = INK,
        strokewidth = 1.5)

    # An open curve also gets an end marker; a closed curve ends where it starts,
    # so its single marker stands for both and carries both labels.
    closed = hypot(x[end] - x[1], y[end] - y[1]) <= 1e-6
    if !closed
        scatter!(ax, [x[end]], [y[end]];
            marker      = :diamond,
            markersize  = 14,
            color       = ANYPLOT_SEQ_MARKS[1.0],
            strokecolor = INK,
            strokewidth = 1.5)
        # Mid-curve anchor, right of the curve
        t_mid = (t[1] + t[end]) / 2
        mid = argmin(abs.(t .- t_mid))
        text!(ax, x[mid], y[mid]; text = t_label(t_mid), color = INK, fontsize = 18,
            align = (:left, :center), offset = (14, 0))
    end

    # True t at the first and last point, in free space beside each marker:
    # closed curve: start above, end below; open curve: start below, end above
    side = closed ? 1 : -1
    text!(ax, x[1], y[1]; text = t_label(t[1]), color = INK, fontsize = 18,
        align = (:center, closed ? :bottom : :top), offset = (0, side * 16))
    text!(ax, x[end], y[end]; text = t_label(t[end]), color = INK, fontsize = 18,
        align = (:center, closed ? :top : :bottom), offset = (0, -side * 16))
end

# Colorbar — shared direction legend for both panels
Colorbar(
    fig[2, length(curves) + 1];
    colormap       = ANYPLOT_SEQ_MARKS,
    limits         = (0.0, 1.0),
    label          = "direction of t →",
    labelsize      = 15,
    ticklabelsize  = 13,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    ticks          = ([0.0, 1.0], ["start", "end"]),
)

colgap!(fig.layout, 20)

save("plot-$(THEME).png", fig; px_per_unit = 2)
