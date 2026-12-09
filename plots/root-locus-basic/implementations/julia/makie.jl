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

# Closed-loop poles of G(s) = K / (s(s+2)(s+4)): roots of s³ + 6s² + 8s + K = 0
function companion_roots(K::Float64)
    A = Float64[0   1   0
                0   0   1
               -K  -8  -6]
    return complex.(eigvals(A))  # always ComplexF64, even when roots are real
end

# Constants
const GAINS      = range(0.0002, 200.0; length = 1200)
const WN_ARCS    = (2.0, 4.0, 6.0)                              # natural frequency circles
const ZETA_LINES = ((0.3, "ζ=0.3"), (0.5, "ζ=0.5"), (0.7, "ζ=0.7"))  # damping-ratio rays

# Columns: set these to your table's column names
const REAL      = "Real Axis"        # role: real
const IMAGINARY = "Imaginary Axis"   # role: imaginary
const GAIN      = "Gain K"           # role: gain
const BRANCH    = "Branch"           # role: branch

# Data: replace this block with your own table, for example df = CSV.read("locus.csv", DataFrame)
# Branches are tracked by nearest-neighbour matching so each stays continuous in K
init     = sort(companion_roots(Float64(GAINS[1])), by = real, rev = true)
n_branch = length(init)
branches = [[c] for c in init]
for k in GAINS[2:end]
    curr      = companion_roots(Float64(k))
    prev_tips = [b[end] for b in branches]
    remaining = collect(1:n_branch)
    assign    = zeros(Int, n_branch)
    for b in 1:n_branch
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
    for b in 1:n_branch
        push!(branches[b], curr[assign[b]])
    end
end
df = DataFrame(
    REAL      => reduce(vcat, [real.(br) for br in branches]),
    IMAGINARY => reduce(vcat, [imag.(br) for br in branches]),
    GAIN      => repeat(collect(GAINS); outer = n_branch),
    BRANCH    => ["Branch from s=$(round(Int, real(init[b])))" for b in 1:n_branch for _ in GAINS],
)

# Plot: reads only df and the constants above
branch_names = collect(unique(skipmissing(df[!, BRANCH])))
rows_of      = [findall(x -> isequal(x, nm), df[!, BRANCH]) for nm in branch_names]
# A missing cell is drawn as a gap (NaN)
bx = [Float64.(coalesce.(df[!, REAL][r], NaN)) for r in rows_of]
by = [Float64.(coalesce.(df[!, IMAGINARY][r], NaN)) for r in rows_of]
bk = [Float64.(coalesce.(df[!, GAIN][r], NaN)) for r in rows_of]

# Open-loop poles are where each branch starts (K → 0)
pole_x = [x[1] for x in bx]
pole_y = [y[1] for y in by]

# Imaginary-axis crossings: sign changes of the real part, interpolated linearly
jw_y, jw_k = Float64[], Float64[]
for b in eachindex(branch_names)
    for i in 1:(length(bx[b]) - 1)
        if bx[b][i] * bx[b][i + 1] < 0
            t = bx[b][i] / (bx[b][i] - bx[b][i + 1])
            push!(jw_y, by[b][i] + t * (by[b][i + 1] - by[b][i]))
            push!(jw_k, bk[b][i] + t * (bk[b][i + 1] - bk[b][i]))
        end
    end
end
has_jw  = !isempty(jw_y)
jw_top  = has_jw ? maximum(jw_y) : 0.0
jw_gain = has_jw ? round(Int, jw_k[argmax(jw_y)]) : 0

x_lo = minimum(filter(isfinite, vcat(bx...))) * 1.2
x_hi = -x_lo / 3
y_hi = maximum(abs.(filter(isfinite, vcat(by...)))) * 1.15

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
    xgridcolor         = gc,
    ygridcolor         = gc,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    aspect             = DataAspect(),
)

# Imaginary axis (stability boundary): thin vertical reference at x=0
vlines!(ax, [0.0]; color = RGBAf(INK.r, INK.g, INK.b, 0.15f0), linewidth = 1.0)

# Constant natural-frequency arcs (left half-plane semicircles, dotted)
for wn in WN_ARCS
    th = range(π / 2, 3π / 2; length = 120)
    lines!(ax, wn .* cos.(th), wn .* sin.(th);
        color     = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
        linestyle = :dot,
        linewidth = 1.0,
    )
end

# Constant damping-ratio lines (dashed radial lines from origin)
for (zeta, lbl) in ZETA_LINES
    phi    = acos(zeta)            # angle from negative real axis
    r_ext  = -x_lo
    sx, sy = -cos(phi), sin(phi)  # unit direction into upper half-plane
    col    = RGBAf(INK.r, INK.g, INK.b, 0.22f0)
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
for b in eachindex(branch_names)
    xs, ys = bx[b], by[b]
    lines!(ax, xs, ys; color = IMPRINT[b], linewidth = 2.5, label = branch_names[b])

    # Direction-of-increasing-K arrow (rotated triangle at 40% along branch)
    n  = length(xs)
    ai = clamp(round(Int, n * 0.40), 2, n - 1)
    dx = xs[ai + 1] - xs[ai - 1]
    dy = ys[ai + 1] - ys[ai - 1]
    scatter!(ax, [xs[ai]], [ys[ai]];
        marker      = :utriangle,
        markersize  = 15,
        color       = IMPRINT[b],
        strokewidth = 0.0,
        rotation    = atan(dy, dx) - π / 2,
    )
end

# Open-loop poles (× markers)
scatter!(ax, pole_x, pole_y;
    marker     = :xcross,
    markersize = 24,
    color      = INK,
    label      = "Open-loop poles (×)",
)

# jω-axis crossings (stability boundary)
if has_jw
    scatter!(ax, zeros(length(jw_y)), jw_y;
        marker      = :diamond,
        markersize  = 16,
        color       = IMPRINT[5],
        strokewidth = 1.5,
        strokecolor = PAGE_BG,
        label       = "jω crossings (K=$(jw_gain))",
    )
    text!(ax, -0.25, jw_top + 0.38;
        text     = "±j$(round(jw_top; digits = 2))\n(K = $(jw_gain))",
        color    = INK_SOFT,
        fontsize = 13,
        align    = (:right, :center),
    )
end

xlims!(ax, x_lo, x_hi)
ylims!(ax, -y_hi, y_hi)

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
