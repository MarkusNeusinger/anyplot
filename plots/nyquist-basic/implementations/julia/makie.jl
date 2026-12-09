# anyplot.ai
# nyquist-basic: Nyquist Plot for Control Systems
# Library: makie 0.22.10 | Julia 1.11.9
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

# Imprint sequential ramp for marks (a coloured line on the page)
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const REAL = "Real"                  # role: real
const IMAG = "Imaginary"             # role: imaginary
const FREQ = "Frequency (rad/s)"     # role: frequency

# Data: replace this block with your own table, for example df = CSV.read("response.csv", DataFrame)
# Open-loop response G(s) = 1 / (s(s+1)(0.5s+1)), 800 log-spaced frequencies
Random.seed!(42)
ω = 10 .^ range(log10(0.04), log10(100.0), length = 800)
G = [1.0 / (im * w * (1 + im * w) * (1 + 0.5 * im * w)) for w in ω]
df = DataFrame(REAL => real.(G), IMAG => imag.(G), FREQ => ω)

# Plot: reads only df and the constants above
freq = coalesce.(df[!, FREQ], NaN)
re_vals = coalesce.(df[!, REAL], NaN)
im_vals = coalesce.(df[!, IMAG], NaN)
log_f = log10.(freq)
log_f_min, log_f_max = extrema(log_f)
mag = hypot.(re_vals, im_vals)

# Gain crossover (|G| = 1) and phase crossover (Im = 0 on the negative real axis)
gc_idx = argmin(replace(abs.(mag .- 1.0), NaN => Inf))
pc_idx = something(findfirst(>=(0.0), im_vals), argmin(abs.(im_vals)))
G_gc = (re_vals[gc_idx], im_vals[gc_idx])
G_pc = (re_vals[pc_idx], im_vals[pc_idx])
f_gc = round(freq[gc_idx]; digits = 2)
f_pc = round(freq[pc_idx]; digits = 2)
phase_margin = round(Int, 180 + atand(G_gc[2], G_gc[1]))
gain_margin = round(1 / abs(G_pc[1]); digits = 1)

# Plot window: critical point, unit circle and the curve from just below the gain crossover on
tail = (freq .>= freq[gc_idx] * 0.6) .& .!isnan.(re_vals) .& .!isnan.(im_vals)
x_lo = min(-1.0, minimum(re_vals[tail])) - 0.5
x_hi = 1.0 + 0.3
y_lo = minimum(im_vals[tail]) - 0.2
y_hi = 1.4
label_lift = 0.07 * (y_hi - y_lo)
θ = range(0.0, 2π, length = 300)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "nyquist-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = REAL,
    ylabel            = IMAG,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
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
hlines!(ax, [0.0]; color = (INK_SOFT, 0.25), linewidth = 1.0)
vlines!(ax, [0.0]; color = (INK_SOFT, 0.25), linewidth = 1.0)

# Unit circle
lines!(ax, cos.(θ), sin.(θ);
    color     = (IMPRINT_PALETTE[3], 0.5),
    linewidth = 1.8,
    linestyle = :dash,
    label     = "Unit circle",
)

# Nyquist curve, coloured by log10 of frequency
lines!(ax, re_vals, im_vals;
    color      = log_f,
    colormap   = ANYPLOT_SEQ_MARKS,
    colorrange = (log_f_min, log_f_max),
    linewidth  = 3.0,
)
lines!(ax, [NaN], [NaN]; color = IMPRINT_PALETTE[1], linewidth = 3.0, label = "G(jω) = 1 / [s(s+1)(0.5s+1)]")

# Direction arrows toward increasing frequency, placed at a share of the sweep
for idx in round.(Int, length(freq) .* [0.1, 0.33, 0.57])
    dx = re_vals[idx + 4] - re_vals[idx]
    dy = im_vals[idx + 4] - im_vals[idx]
    nd = hypot(dx, dy)
    arrows2d!(ax, [re_vals[idx]], [im_vals[idx]], [dx / nd * 0.12], [dy / nd * 0.12];
        shaftwidth = 3,
        tipwidth   = 14,
        tiplength  = 14,
        color      = INK,
    )
end

# Gain margin segment from the phase crossover to the critical point
lines!(ax, [G_pc[1], -1.0], [0.0, 0.0];
    color     = (INK_SOFT, 0.55),
    linewidth = 2.0,
    linestyle = :dot,
)
text!(ax, (G_pc[1] - 1.0) / 2, label_lift;
    text     = "GM = $(gain_margin)",
    color    = INK_SOFT,
    fontsize = 13,
    align    = (:center, :bottom),
)

# Phase crossover, gain crossover and critical point
scatter!(ax, [G_pc[1]], [G_pc[2]];
    color       = IMPRINT_PALETTE[4],
    markersize  = 18,
    marker      = :circle,
    strokewidth = 2,
    strokecolor = ELEVATED_BG,
    label       = "Phase crossover (ω = $(f_pc) rad/s)",
)
scatter!(ax, [G_gc[1]], [G_gc[2]];
    color       = IMPRINT_PALETTE[6],
    markersize  = 18,
    marker      = :diamond,
    strokewidth = 2,
    strokecolor = ELEVATED_BG,
    label       = "Gain crossover (ω = $(f_gc) rad/s)",
)
scatter!(ax, [-1.0], [0.0];
    color       = IMPRINT_PALETTE[5],
    markersize  = 24,
    marker      = :xcross,
    strokewidth = 3,
    label       = "Critical point (-1, 0)",
)

# Frequency annotations, each beside the point it names
text!(ax, G_pc[1] + 0.07, G_pc[2] + 0.2;
    text     = "ω = $(f_pc) rad/s",
    color    = IMPRINT_PALETTE[4],
    fontsize = 13,
)
text!(ax, -1.0, -label_lift;
    text     = "(-1, 0)",
    color    = IMPRINT_PALETTE[5],
    fontsize = 13,
    align    = (:center, :top),
)
text!(ax, G_gc[1] - 0.2, G_gc[2] - 0.12;
    text     = "ω = $(f_gc) rad/s, PM ≈ $(phase_margin)°",
    color    = IMPRINT_PALETTE[6],
    fontsize = 13,
    align    = (:right, :top),
)

xlims!(ax, x_lo, x_hi)
ylims!(ax, y_lo, y_hi)

axislegend(ax;
    position        = :rt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = (INK_SOFT, 0.3),
    labelsize       = 12,
    labelcolor      = INK,
    rowgap          = 4,
)

Colorbar(fig[1, 2];
    colormap       = ANYPLOT_SEQ_MARKS,
    limits         = (log_f_min, log_f_max),
    label          = "log₁₀(ω)  [rad/s]",
    labelsize      = 14,
    labelcolor     = INK,
    ticklabelsize  = 12,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    width          = 30,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
