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
const IMPRINT     = [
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
const REAL   = "Real axis σ (rad/s)"       # role: real
const IMAG   = "Imaginary axis jω (rad/s)" # role: imaginary
const GAIN   = "Gain K"                    # role: gain
const BRANCH = "Branch"                    # role: branch

# Data: open-loop G(s) = K / (s(s+2)(s+4)); closed-loop poles solve s³ + 6s² + 8s + K = 0.
# Replace this block with your own table, for example df = CSV.read("locus.csv", DataFrame)
const OL_POLES = [0.0, -2.0, -4.0]

# Companion-matrix roots of prod(s - p) + K for open-loop poles `poles` and gain K
function companion_roots(poles, K)
    coef = [1.0]
    for p in poles
        coef = vcat(coef, 0.0) .- p .* vcat(0.0, coef)   # multiply by (s - p)
    end
    coef[end] += K
    n = length(poles)
    A = zeros(n, n)
    A[1:n-1, 2:n] = Matrix(1.0I, n - 1, n - 1)
    A[n, :] = -reverse(coef[2:end])
    return complex.(eigvals(A))  # always ComplexF64, even when roots are real
end

# Breakaway gain: the extremum of K(s) = −s(s+2)(s+4) on the real axis between the two right-hand poles
s_break = -2 + 2 / sqrt(3)
K_break = -real(s_break * (s_break + 2) * (s_break + 4))

# Gain grid: even in K, plus a dense log-spaced bundle either side of the breakaway
# so the branches meet on the real axis and leave it at 90°
K_grid = sort(unique(vcat(
    range(0.0002, 200.0; length = 1200),
    K_break .- 10.0 .^ range(-8, 0.5; length = 80),
    K_break .+ 10.0 .^ range(-8, 0.5; length = 80),
    K_break,
)))
K_grid = filter(>(0), K_grid)

# Track each branch by nearest-neighbour matching between consecutive gains
# Sort descending by real part: branch 1 (green) ← pole at s=0 (closest to jω axis)
n_br     = length(OL_POLES)
init     = sort(companion_roots(OL_POLES, K_grid[1]), by = real, rev = true)
branches = [[c] for c in init]
for k in K_grid[2:end]
    curr      = companion_roots(OL_POLES, k)
    prev_tips = [b[end] for b in branches]
    remaining = collect(1:n_br)
    assign    = zeros(Int, n_br)
    for b in 1:n_br
        best_pos, best_d = 1, Inf
        for (pos, j) in enumerate(remaining)
            d = abs(curr[j] - prev_tips[b])
            if d < best_d
                best_d   = d
                best_pos = pos
            end
        end
        assign[b] = remaining[best_pos]
        deleteat!(remaining, best_pos)
    end
    for b in 1:n_br
        push!(branches[b], curr[assign[b]])
    end
end

pole_name(p) = "Branch from s=" * replace(isinteger(p) ? string(Int(p)) : string(p), "-" => "−")
pole_order = sort(OL_POLES, rev = true)
df = DataFrame(
    REAL   => reduce(vcat, [real.(b) for b in branches]),
    IMAG   => reduce(vcat, [imag.(b) for b in branches]),
    GAIN   => repeat(K_grid, n_br),
    BRANCH => repeat(pole_name.(pole_order); inner = length(K_grid)),
)

# Plot: reads only df and the constants above
branch_names = unique(df[!, BRANCH])

# Open-loop poles: where each branch starts (gain → 0)
pole_x = [coalesce(df[findfirst(isequal(n), df[!, BRANCH]), REAL], NaN) for n in branch_names]

# jω-axis crossings: where a branch passes from the left to the right half-plane
cross_y, cross_k = Float64[], Float64[]
for name in branch_names
    rows = df[coalesce.(df[!, BRANCH] .== name, false), :]
    xs, ys, ks = coalesce.(rows[!, REAL], NaN), coalesce.(rows[!, IMAG], NaN), coalesce.(rows[!, GAIN], NaN)
    for i in 1:length(xs)-1
        if xs[i] < 0 <= xs[i+1]
            t = -xs[i] / (xs[i+1] - xs[i])
            push!(cross_y, ys[i] + t * (ys[i+1] - ys[i]))
            push!(cross_k, ks[i] + t * (ks[i+1] - ks[i]))
        end
    end
end

# Frame: square data window so DataAspect fills the square canvas
y_lim = ceil(1.2 * maximum(abs.(skipmissing(df[!, IMAG]))))
x_lo  = floor(minimum(skipmissing(df[!, REAL])) - 1.0)
x_hi  = x_lo + 2 * y_lim

# Grid color (INK at 12% opacity)
gc = RGBAf(INK.r, INK.g, INK.b, 0.12f0)

# Figure — square canvas → 2400×2400 output; DataAspect preserves s-plane geometry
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
    ylabel             = IMAG,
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
    xgridcolor         = gc,
    ygridcolor         = gc,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    aspect             = DataAspect(),
)

# Imaginary axis (stability boundary): thin vertical reference at x=0
vlines!(ax, [0.0]; color = RGBAf(INK.r, INK.g, INK.b, 0.15), linewidth = 1.0)

# Constant natural-frequency arcs (left half-plane semicircles, dotted)
for wn in (2.0, 4.0, 6.0)
    th = range(π / 2, 3π / 2; length = 120)
    lines!(ax, wn .* cos.(th), wn .* sin.(th);
        color     = RGBAf(INK.r, INK.g, INK.b, 0.15),
        linestyle = :dot,
        linewidth = 1.0,
    )
end

# Constant damping-ratio lines (dashed radial lines from origin)
for (zeta, lbl) in ((0.3, "ζ=0.3"), (0.5, "ζ=0.5"), (0.7, "ζ=0.7"))
    phi    = acos(zeta)            # angle from negative real axis
    r_ext  = abs(x_lo)
    sx, sy = -cos(phi), sin(phi)  # unit direction into upper half-plane
    col    = RGBAf(INK.r, INK.g, INK.b, 0.22)
    lines!(ax, [0.0, r_ext * sx], [0.0,  r_ext * sy]; color = col, linestyle = :dash, linewidth = 1.2)
    lines!(ax, [0.0, r_ext * sx], [0.0, -r_ext * sy]; color = col, linestyle = :dash, linewidth = 1.2)
    text!(ax, 0.52 * r_ext * sx + 0.15, 0.52 * r_ext * sy;
        text     = lbl,
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:left, :center),
    )
end

# Locus branches with direction arrows
for (b, name) in enumerate(branch_names)
    rows = df[coalesce.(df[!, BRANCH] .== name, false), :]
    xs, ys, ks = coalesce.(rows[!, REAL], NaN), coalesce.(rows[!, IMAG], NaN), coalesce.(rows[!, GAIN], NaN)
    lines!(ax, xs, ys; color = IMPRINT[mod1(b, length(IMPRINT))], linewidth = 2.5, label = name)

    # Direction-of-increasing-K arrow (rotated triangle at 40% of the gain range)
    ai = clamp(argmin(abs.(ks .- 0.4 * maximum(ks))), 2, length(xs) - 1)
    dx = xs[ai + 1] - xs[ai - 1]
    dy = ys[ai + 1] - ys[ai - 1]
    scatter!(ax, [xs[ai]], [ys[ai]];
        marker      = :utriangle,
        markersize  = 15,
        color       = IMPRINT[mod1(b, length(IMPRINT))],
        strokewidth = 0.0,
        rotation    = atan(dy, dx) - π / 2,
    )
end

# Open-loop poles (× markers)
scatter!(ax, pole_x, zeros(length(pole_x));
    marker     = :xcross,
    markersize = 24,
    color      = INK,
    label      = "Open-loop poles (×)",
)

# jω-axis crossings (stability boundary)
if !isempty(cross_y)
    k_cross = round(Int, sum(cross_k) / length(cross_k))
    scatter!(ax, zeros(length(cross_y)), cross_y;
        marker      = :diamond,
        markersize  = 16,
        color       = IMPRINT[5],
        strokewidth = 1.5,
        strokecolor = PAGE_BG,
        label       = "jω crossings (K=$(k_cross))",
    )
    jw_top = maximum(cross_y)
    text!(ax, 0.04 * (x_hi - x_lo), jw_top - 0.04 * (x_hi - x_lo);
        text     = "±j$(round(jw_top; digits = 2)) (K = $(k_cross))",
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:left, :center),
    )
end

xlims!(ax, x_lo, x_hi)
ylims!(ax, -y_lim, y_lim)

axislegend(ax;
    position        = :lb,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    rowgap          = 3,
)

save(joinpath(@__DIR__, "plot-$(THEME).png"), fig; px_per_unit = 2)
