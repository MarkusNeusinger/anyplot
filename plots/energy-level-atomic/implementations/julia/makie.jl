# anyplot.ai
# energy-level-atomic: Atomic Energy Level Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens — Imprint palette, theme-adaptive chrome
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 brand green
    colorant"#C475FD",  # 2 lavender
    colorant"#4467A3",  # 3 blue
    colorant"#BD8233",  # 4 ochre
    colorant"#AE3030",  # 5 matte red
    colorant"#2ABCCD",  # 6 cyan
    colorant"#954477",  # 7 rose
    colorant"#99B314",  # 8 lime
]

# Constants — hydrogen: E_n = -13.6 / n² eV, λ = hc / ΔE with hc = 1240 eV·nm
const RYDBERG_EV = 13.6
const HC_EV_NM   = 1240.0

# Columns: set these to your table's column names
const LEVEL         = "Level"            # role: level
const ENERGY        = "Energy (eV)"      # role: energy
const TRANSITION_TO = "Transition to"    # role: transition_to
const WAVELENGTH    = "Wavelength (nm)"  # role: wavelength

# Data: replace this block with your own table, for example df = CSV.read("levels.csv", DataFrame)
# One row per level, repeated once per transition that starts at it
emissions = [(2, 1), (3, 1), (4, 1), (3, 2), (4, 2), (5, 2), (4, 3), (5, 3)]  # (from n, to n)
rows = [(n, lo) for n in 1:6 for lo in (any(t -> t[1] == n, emissions) ? [t[2] for t in emissions if t[1] == n] : [0])]
df = DataFrame(
    LEVEL => ["n = $n" for (n, lo) in rows],
    ENERGY => [-RYDBERG_EV / n^2 for (n, lo) in rows],
    TRANSITION_TO => [lo == 0 ? missing : "n = $lo" for (n, lo) in rows],
    WAVELENGTH => [lo == 0 ? missing : HC_EV_NM / (RYDBERG_EV * (1 / lo^2 - 1 / n^2)) for (n, lo) in rows],
)

# Plot: reads only df and the constants above
level_names  = unique(df[!, LEVEL])
n_levels     = length(level_names)
energies     = [first(skipmissing(df[df[!, LEVEL] .== name, ENERGY])) for name in level_names]
# A table with energies above 0 gets a linear axis without the ionization limit; bound levels
# only get a square-root axis, which spreads the gaps that shrink toward the limit
sqrt_scale   = all(energies .<= 0)
ypos(e)      = sqrt_scale ? sign(e) * sqrt(abs(e)) : e
level_y      = ypos.(energies)
level_pos    = Dict(name => level_y[i] for (i, name) in enumerate(level_names))
span         = maximum(level_y) - minimum(level_y)
ionization_y = 0.0
ytick_pos    = sqrt_scale ? [level_y; ionization_y] : level_y
ytick_labels = [@sprintf("%.2f", e) for e in energies]
sqrt_scale && push!(ytick_labels, "0")
y_title      = sqrt_scale ? "Energy (eV), square-root scale" : ENERGY
y_low        = minimum(level_y) - 0.13 * span
y_high       = (sqrt_scale ? ionization_y : maximum(level_y)) + 0.08 * span
label_pad    = 0.012 * span

# Transitions ordered by the level they end on, longest wavelength first; the
# spectral region comes from the wavelength
trans = dropmissing(df, [TRANSITION_TO, WAVELENGTH])
trans = trans[[haskey(level_pos, t) for t in trans[!, TRANSITION_TO]], :]
trans = sort(trans, [TRANSITION_TO, order(WAVELENGTH, rev = true)])
region(w) = w < 400 ? "Lyman (UV)" : w < 750 ? "Balmer (visible)" : "Paschen (IR)"
trans_series = region.(trans[!, WAVELENGTH])
series       = unique(trans_series)

# Schematic horizontal layout: arrows of one series sit together
x_line_start = 0.06
x_line_end   = 0.90
x_label      = 0.92
arrow_dx     = 0.085
arrow_x      = [x_line_start + 0.05 + arrow_dx * (i - 1) + 0.04 * (findfirst(==(s), series) - 1)
                for (i, s) in enumerate(trans_series)]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title               = "energy-level-atomic · julia · makie · anyplot.ai",
    titlesize           = 22,
    titlecolor          = INK,
    ylabel              = y_title,
    ylabelcolor         = INK,
    ylabelsize          = 18,
    yticklabelcolor     = INK_SOFT,
    yticklabelsize      = 16,
    yticks              = (ytick_pos, ytick_labels),
    backgroundcolor     = PAGE_BG,
    topspinevisible     = false,
    rightspinevisible   = false,
    bottomspinevisible  = false,
    leftspinecolor      = INK_SOFT,
    ytickcolor          = INK_SOFT,
    xticksvisible       = false,
    xticklabelsvisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
)

# Energy level lines with quantum-number labels
for (n, name) in enumerate(level_names)
    lines!(ax, [x_line_start, x_line_end], [level_y[n], level_y[n]];
           color = INK_SOFT, linewidth = 2.6)
    text!(ax, x_label, level_y[n]; text = name, color = INK,
          fontsize = 16, align = (:left, :center))
end

# Ionization limit (n = ∞, 0 eV), dashed to tell it apart from the levels
if sqrt_scale
    lines!(ax, [x_line_start, x_line_end], [ionization_y, ionization_y];
           color = INK_MUTED, linewidth = 2.0, linestyle = :dash)
    text!(ax, x_label, ionization_y; text = "n = ∞ (ionized)", color = INK_MUTED,
          fontsize = 16, align = (:left, :center))
end

# Emission arrows, colored by spectral series, with wavelength labels
for i in 1:nrow(trans)
    color = IMPRINT_PALETTE[findfirst(==(trans_series[i]), series)]
    y_from, y_to = level_pos[trans[i, LEVEL]], level_pos[trans[i, TRANSITION_TO]]
    arrows2d!(ax, [arrow_x[i]], [y_from], [0.0], [y_to - y_from];
              color = color, shaftwidth = 3.2, tipwidth = 15, tiplength = 16)
    text!(ax, arrow_x[i] + 0.014, y_to + label_pad;
          text = @sprintf("%d nm", round(Int, trans[i, WAVELENGTH])),
          color = color, fontsize = 15, align = (:left, :bottom))
end

# Series legend
Legend(fig[1, 1],
       [LineElement(color = IMPRINT_PALETTE[i], linewidth = 4) for i in eachindex(series)],
       series;
       tellwidth = false, tellheight = false,
       halign = :center, valign = :bottom, orientation = :horizontal,
       framevisible = false, labelcolor = INK, labelsize = 16, padding = (0, 0, 8, 8))

xlims!(ax, 0.0, 1.08)
ylims!(ax, y_low, y_high)

save("plot-$(THEME).png", fig; px_per_unit = 2)
