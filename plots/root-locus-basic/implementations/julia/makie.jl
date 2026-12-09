# anyplot.ai
# root-locus-basic: Root Locus Plot for Control Systems
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-18

using CairoMakie
using Colors
using DataFrames
using LinearAlgebra

# Theme tokens — Imprint palette
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first categorical series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const REAL      = "Real axis σ (rad/s)"       # role: real
const IMAGINARY = "Imaginary axis jω (rad/s)"  # role: imaginary
const GAIN      = "Gain K"                    # role: gain
const BRANCH    = "Branch"                    # role: branch

# Data: closed-loop poles of G(s) = K / (s(s+2)(s+4)), characteristic
# equation s³ + 6s² + 8s + K = 0, tracked branch by branch as K grows.
# Replace this block with your own table, for example df = CSV.read("locus.csv", DataFrame)

# Roots of the characteristic polynomial as eigenvalues of its companion matrix
function companion_roots(K)
    A = [0.0  1.0  0.0
         0.0  0.0  1.0
         -K  -8.0 -6.0]
    return complex.(eigvals(A))  # always ComplexF64, even when the roots are real
end

# Log-spaced gains, refined around the breakaway point (dK/ds = 0 at s = -0.845)
# so the two branches leave the real axis at the breakaway, not on a chord
s_break = (-12 + sqrt(144 - 96)) / 6
K_break = -(s_break^3 + 6 * s_break^2 + 8 * s_break)
gains = sort(unique(vcat(
    10 .^ range(-3, log10(200.0); length = 900),
    range(0.9 * K_break, 1.1 * K_break; length = 400),
    K_break,
)))

# Sort descending by real part: branch 1 starts at the pole closest to the jω axis
tips = sort(companion_roots(gains[1]), by = real, rev = true)
paths = [[tip] for tip in tips]
for k in gains[2:end]
    curr      = companion_roots(k)
    remaining = collect(eachindex(curr))
    for path in paths
        pos = argmin([abs(curr[j] - path[end]) for j in remaining])
        push!(path, curr[remaining[pos]])
        deleteat!(remaining, pos)
    end
end

df = DataFrame(
    BRANCH    => ["Branch from s=$(round(Int, real(path[1])))" for path in paths for _ in gains],
    GAIN      => repeat(gains, length(paths)),
    REAL      => [real(z) for path in paths for z in path],
    IMAGINARY => [imag(z) for path in paths for z in path],
)

# Plot: reads only df and the constants above
branch_names = unique(df[!, BRANCH])
rows_of      = [df[isequal.(df[!, BRANCH], name), :] for name in branch_names]
poles        = [(r[1, REAL], r[1, IMAGINARY]) for r in rows_of]

# jω-axis crossings: where a branch passes from the left to the right half-plane
cross_x, cross_y, cross_k = Float64[], Float64[], Float64[]
for r in rows_of
    re = coalesce.(r[!, REAL], NaN)
    for i in 1:(length(re) - 1)
        if re[i] < 0 <= re[i + 1]
            t = -re[i] / (re[i + 1] - re[i])
            push!(cross_x, 0.0)
            push!(cross_y, r[i, IMAGINARY] + t * (r[i + 1, IMAGINARY] - r[i, IMAGINARY]))
            push!(cross_k, r[i, GAIN] + t * (r[i + 1, GAIN] - r[i, GAIN]))
        end
    end
end
upper = isempty(cross_y) ? 0 : argmax(cross_y)

# Square plane with the origin in view: data-derived limits, 1:3 left/right split
x_lo = 1.1 * minimum(skipmissing(df[!, REAL]))
x_hi = -x_lo / 3
half = (x_hi - x_lo) / 2
r_ext = max(abs(x_lo), x_hi, half)

grid_color = RGBAf(INK.r, INK.g, INK.b, 0.12f0)
ref_color  = RGBAf(INK.r, INK.g, INK.b, 0.15f0)

# Square canvas → 2400×2400 output; DataAspect preserves s-plane geometry
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "root-locus-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = REAL,
    ylabel             = IMAGINARY,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = grid_color,
    ygridcolor         = grid_color,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = LinearTicks(8),
    yticks             = LinearTicks(8),
    aspect             = DataAspect(),
)

# Imaginary axis (stability boundary): thin vertical reference at x = 0
vlines!(ax, [0.0]; color = ref_color, linewidth = 1.0)

# Constant natural-frequency arcs (left half-plane semicircles, dotted)
for wn in (2.0, 4.0, 6.0)
    th = range(π / 2, 3π / 2; length = 120)
    lines!(ax, wn .* cos.(th), wn .* sin.(th); color = ref_color, linestyle = :dot, linewidth = 1.0)
end

# Constant damping-ratio lines (dashed rays from the origin)
for zeta in (0.3, 0.5, 0.7)
    phi    = acos(zeta)               # angle from the negative real axis
    sx, sy = -cos(phi), sin(phi)      # unit direction into the upper half-plane
    col    = RGBAf(INK.r, INK.g, INK.b, 0.22f0)
    lines!(ax, [0.0, r_ext * sx], [0.0,  r_ext * sy]; color = col, linestyle = :dash, linewidth = 1.2)
    lines!(ax, [0.0, r_ext * sx], [0.0, -r_ext * sy]; color = col, linestyle = :dash, linewidth = 1.2)
    text!(ax, 0.52 * r_ext * sx + 0.15, 0.52 * r_ext * sy;
        text     = "ζ=$(zeta)",
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:left, :center),
    )
end

# Locus branches with a direction-of-increasing-K arrow at 40% of each branch
for (b, r) in enumerate(rows_of)
    xs, ys = coalesce.(r[!, REAL], NaN), coalesce.(r[!, IMAGINARY], NaN)
    lines!(ax, xs, ys; color = IMPRINT_PALETTE[mod1(b, length(IMPRINT_PALETTE))], linewidth = 2.5, label = branch_names[b])

    ai = clamp(round(Int, length(xs) * 0.40), 2, length(xs) - 1)
    scatter!(ax, [xs[ai]], [ys[ai]];
        marker      = :utriangle,
        markersize  = 15,
        color       = IMPRINT_PALETTE[mod1(b, length(IMPRINT_PALETTE))],
        strokewidth = 0.0,
        rotation    = atan(ys[ai + 1] - ys[ai - 1], xs[ai + 1] - xs[ai - 1]) - π / 2,
    )
end

# Open-loop poles (× markers); the plant has no finite zeros
scatter!(ax, first.(poles), last.(poles);
    marker     = :xcross,
    markersize = 24,
    color      = INK,
    label      = "Open-loop poles (×)",
)

# jω-axis crossings (stability boundary)
scatter!(ax, cross_x, cross_y;
    marker      = :diamond,
    markersize  = 16,
    color       = IMPRINT_PALETTE[5],
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
    label       = upper == 0 ? "jω crossings" : "jω crossings (K=$(round(Int, cross_k[upper])))",
)
if upper > 0
    text!(ax, -0.025 * half, cross_y[upper] + 0.08 * half;
        text     = "±j$(round(cross_y[upper]; digits = 2))\n(K = $(round(Int, cross_k[upper])))",
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:right, :center),
    )
end

xlims!(ax, x_lo, x_hi)
ylims!(ax, -half, half)

axislegend(ax;
    position        = :rt,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    rowgap          = 3,
)

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
