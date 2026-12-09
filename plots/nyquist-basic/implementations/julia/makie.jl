# anyplot.ai
# nyquist-basic: Nyquist Plot for Control Systems
# Library: makie 0.24.9 | Julia 1.11.9
# Quality: pending | Created: 2026-06-17

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Constants
const VIEW_SHARE = 0.75  # the plot window frames the 75 % of points with the smallest |G|

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (rad/s)"  # role: frequency
const REAL_PART = "Real"               # role: real
const IMAG_PART = "Imaginary"          # role: imaginary

# Data: replace this block with your own table, for example df = CSV.read("response.csv", DataFrame)
# Open loop G(s) = 1 / (s (s + 1) (0.5 s + 1)), evaluated at s = jω
Random.seed!(42)
ω = 10 .^ range(log10(0.04), log10(100.0); length = 800)
G = [1.0 / (im * w * (1 + im * w) * (1 + 0.5 * im * w)) for w in ω]
df = DataFrame(FREQUENCY => ω, REAL_PART => real.(G), IMAG_PART => imag.(G))

# Plot: reads only df and the constants above
rows = dropmissing(df, [FREQUENCY, REAL_PART, IMAG_PART])
freq = rows[!, FREQUENCY]
re_vals = rows[!, REAL_PART]
im_vals = rows[!, IMAG_PART]
mag = hypot.(re_vals, im_vals)

# Gain crossover (|G| = 1) and phase crossover (phase = -180°)
gc_idx = argmin(abs.(mag .- 1.0))
pc_idx = argmin(abs.(atan.(im_vals, re_vals) .+ π))
phase_margin = round(Int, 180 + rad2deg(atan(im_vals[gc_idx], re_vals[gc_idx])))

# Square plot window around the part of the curve closest to the origin
shown = mag .<= sort(mag)[ceil(Int, VIEW_SHARE * length(mag))]
x_lo, x_hi = extrema(vcat(re_vals[shown], -1.0, 1.0))
y_lo, y_hi = extrema(vcat(im_vals[shown], -1.0, 1.0))
half = 0.5 * max(x_hi - x_lo, y_hi - y_lo) * 1.12
x_mid = (x_lo + x_hi) / 2
y_mid = (y_lo + y_hi) / 2

# Direction arrows at even steps of arc length along the visible curve
shown_idx = findall(shown)
arc = cumsum(vcat(0.0, hypot.(diff(re_vals[shown_idx]), diff(im_vals[shown_idx]))))
arrow_idx = [shown_idx[findfirst(>=(f * arc[end]), arc)] for f in (0.2, 0.5, 0.8)]
arrow_len = 0.2 * half
tail_x, tail_y, dir_x, dir_y = Float64[], Float64[], Float64[], Float64[]
for i in arrow_idx
    dx = re_vals[i + 1] - re_vals[i - 1]
    dy = im_vals[i + 1] - im_vals[i - 1]
    n = hypot(dx, dy)
    push!(dir_x, dx / n * arrow_len)
    push!(dir_y, dy / n * arrow_len)
    push!(tail_x, re_vals[i] - dx / n * arrow_len / 2)
    push!(tail_y, im_vals[i] - dy / n * arrow_len / 2)
end

θ = range(0.0, 2π; length = 300)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str  = "nyquist-basic · julia · makie · anyplot.ai"
title_size = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 20

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    xlabel            = REAL_PART,
    ylabel            = IMAG_PART,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    aspect            = DataAspect(),
)

# Axes through the origin
hlines!(ax, [0.0]; color = (INK_SOFT, 0.3), linewidth = 1.0)
vlines!(ax, [0.0]; color = (INK_SOFT, 0.3), linewidth = 1.0)

# Unit circle, subordinate to the response
lines!(ax, cos.(θ), sin.(θ);
    color     = (IMPRINT_PALETTE[3], 0.6),
    linewidth = 2.0,
    linestyle = :dash,
    label     = "Unit circle",
)

# Open-loop response in frequency order
lines!(ax, re_vals, im_vals;
    color     = IMPRINT_PALETTE[1],
    linewidth = 3.5,
    label     = "G(jω) = 1 / [s(s+1)(0.5s+1)]",
)

# Direction of increasing frequency
arrows2d!(ax, tail_x, tail_y, dir_x, dir_y;
    shaftwidth = 0,
    tipwidth   = 16,
    tiplength  = 20,
    color      = INK,
)

# Key points
scatter!(ax, [re_vals[pc_idx]], [im_vals[pc_idx]];
    color       = IMPRINT_PALETTE[4],
    markersize  = 18,
    marker      = :circle,
    strokewidth = 2,
    strokecolor = ELEVATED_BG,
    label       = "Phase crossover",
)
scatter!(ax, [re_vals[gc_idx]], [im_vals[gc_idx]];
    color       = IMPRINT_PALETTE[6],
    markersize  = 18,
    marker      = :diamond,
    strokewidth = 2,
    strokecolor = ELEVATED_BG,
    label       = "Gain crossover",
)
scatter!(ax, [-1.0], [0.0];
    color       = IMPRINT_PALETTE[5],
    markersize  = 24,
    marker      = :xcross,
    strokewidth = 3,
    label       = "Critical point (-1, 0)",
)

# Frequency annotations, each beside the point it names
text!(ax, re_vals[pc_idx], im_vals[pc_idx];
    text   = "ω = $(round(freq[pc_idx]; digits = 2)) rad/s",
    color  = IMPRINT_PALETTE[4],
    fontsize = 13,
    offset = (14, -14),
    align  = (:left, :top),
)
text!(ax, re_vals[gc_idx], im_vals[gc_idx];
    text   = "ω = $(round(freq[gc_idx]; digits = 2)) rad/s, PM ≈ $(phase_margin)°",
    color  = IMPRINT_PALETTE[6],
    fontsize = 13,
    offset = (-30, 0),
    align  = (:right, :center),
)
text!(ax, -1.0, 0.0;
    text   = "(-1, 0)",
    color  = IMPRINT_PALETTE[5],
    fontsize = 13,
    offset = (-16, 16),
    align  = (:right, :bottom),
)

xlims!(ax, x_mid - half, x_mid + half)
ylims!(ax, y_mid - half, y_mid + half)

axislegend(ax;
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = (INK_SOFT, 0.3),
    labelsize       = 13,
    labelcolor      = INK,
    rowgap          = 4,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
