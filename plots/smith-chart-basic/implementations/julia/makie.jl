# anyplot.ai
# smith-chart-basic: Smith Chart for RF/Impedance
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens — Imprint palette, theme-adaptive chrome
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1 — always first series
const GRID     = RGBAf(INK.r, INK.g, INK.b, 0.35)

# Constants
const Z0 = 50.0  # reference impedance, ohms

# Columns: set these to your table's column names
const FREQUENCY = "Frequency (Hz)"    # role: frequency
const Z_REAL    = "Resistance (ohm)"  # role: z_real
const Z_IMAG    = "Reactance (ohm)"   # role: z_imag

# Data: antenna feed impedance across a parallel-RLC resonance (S11 sweep, 1-6 GHz);
# replace this block with your own table, for example df = CSV.read("s11.csv", DataFrame)
frequency_hz = collect(range(1.0e9, 6.0e9, length = 40))
omega        = 2π .* frequency_hz
# 75 ohm radiation resistance, 2 nH feed inductance, 1.034 pF feed capacitance (resonance near 3.5 GHz)
admittance = (1 / 75.0) .+ (im .* omega .* 1.034e-12) .+ (1 ./ (im .* omega .* 2.0e-9))
impedance  = 1 ./ admittance
df = DataFrame(
    FREQUENCY => frequency_hz,
    Z_REAL => real.(impedance),
    Z_IMAG => imag.(impedance),
)

# Plot: reads only df and the constants above
z_norm        = (df[!, Z_REAL] .+ im .* df[!, Z_IMAG]) ./ Z0
gamma         = (z_norm .- 1) ./ (z_norm .+ 1)
gamma_re      = real.(gamma)
gamma_im      = imag.(gamma)
frequency_ghz = df[!, FREQUENCY] ./ 1.0e9
n_points      = nrow(df)

# Smith chart grid geometry
n_circle = 300
theta    = range(0.0, 2π, length = n_circle)
r_values = [0.2, 0.5, 1.0, 2.0, 5.0]  # constant-resistance circles
x_values = [0.2, 0.5, 1.0, 2.0, 5.0]  # constant-reactance arcs (±)
n_arc    = 2000

# Title — fontsize scales down for titles longer than the 67-char baseline
title_str  = "Antenna S11 Sweep · smith-chart-basic · julia · makie · anyplot.ai"
n_title    = length(title_str)
title_size = round(Int, 20 * (n_title > 67 ? 67.0 / n_title : 1.0))

# Figure — square canvas (2400×2400 via px_per_unit=2): a Smith chart is a
# circular diagram with no preferred horizontal axis
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_size,
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    topspinevisible    = false,
    bottomspinevisible = false,
)

xlims!(ax, -1.3, 1.3)
ylims!(ax, -1.3, 1.3)

# Chart boundary — |Γ| = 1, total reflection
lines!(ax, cos.(theta), sin.(theta); color = INK_SOFT, linewidth = 2.2)

# Zero-reactance diameter — the matched condition Z = Z0 sits at the origin
lines!(ax, [-1.0, 1.0], [0.0, 0.0]; color = GRID, linewidth = 1.4)

# Constant-resistance circles r = 0.2, 0.5, 1, 2, 5 — always fully inside the unit disk
for r in r_values
    cx     = r / (1 + r)
    radius = 1 / (1 + r)
    lines!(ax, cx .+ radius .* cos.(theta), radius .* sin.(theta);
        color = GRID, linewidth = 1.4)
end

# Constant-reactance arcs x = ±0.2, ±0.5, ±1, ±2, ±5 — trimmed to the unit disk.
# Every such circle passes through Γ = 1; the disk-interior stretch is found by
# walking outward from that anchor point in both angular directions.
for x in vcat(x_values, -x_values)
    rc     = 1.0 / x
    radius = abs(rc)
    anchor = rc > 0 ? -π / 2 : π / 2
    psi    = range(-π, π, length = n_arc)
    phi    = anchor .+ psi
    px     = 1.0 .+ radius .* cos.(phi)
    py     = rc .+ radius .* sin.(phi)
    inside = (px .^ 2 .+ py .^ 2) .<= 1.0 + 1.0e-6

    mid = n_arc ÷ 2 + 1
    lo, hi = mid, mid
    while lo > 1 && inside[lo - 1]
        lo -= 1
    end
    while hi < n_arc && inside[hi + 1]
        hi += 1
    end

    lines!(ax, px[lo:hi], py[lo:hi]; color = GRID, linewidth = 1.4)
end

# Matched-condition point — Z = Z0, Γ = 0
scatter!(ax, [0.0], [0.0]; color = INK_SOFT, markersize = 6, strokewidth = 0)

# Impedance locus — antenna feed impedance trajectory across the frequency sweep
lines!(ax, gamma_re, gamma_im; color = BRAND, linewidth = 2.75)
scatter!(ax, gamma_re, gamma_im;
    color = BRAND, markersize = 9, strokewidth = 1.0, strokecolor = PAGE_BG)

# Frequency labels at key points along the locus
label_idx = [1, round(Int, n_points / 2), n_points]
for i in label_idx
    gx, gy       = gamma_re[i], gamma_im[i]
    r_i          = hypot(gx, gy)
    dir_x, dir_y = r_i > 1.0e-6 ? (gx / r_i, gy / r_i) : (1.0, 0.0)
    # Near the |Γ| = 1 boundary the label sits just outside the circle, anchored
    # on its inner corner so the boundary line never runs through the text
    near_edge    = r_i + 0.10 > 0.85
    lx, ly       = near_edge ? (1.04 * dir_x, 1.04 * dir_y) : (gx + 0.10 * dir_x, gy + 0.10 * dir_y)
    label_align  = near_edge ?
        (dir_x < 0 ? :right : :left, dir_y < 0 ? :top : :bottom) : (:center, :center)

    scatter!(ax, [gx], [gy];
        color = BRAND, markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG)
    text!(ax, lx, ly; text = "$(round(frequency_ghz[i], digits = 1)) GHz",
        color = INK, fontsize = 15, align = label_align)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
