# anyplot.ai
# line-reaction-coordinate: Reaction Coordinate Energy Diagram
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const COORDINATE = "Reaction Coordinate"        # role: reaction_coordinate
const ENERGY = "Potential Energy (kJ/mol)"      # role: energy

# Data: replace this block with your own table, for example df = CSV.read("profile.csv", DataFrame)
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
Random.seed!(42)
x_vals = collect(LinRange(0.0, 1.0, 300))
baseline = 50.0 .+ (20.0 - 50.0) .* x_vals
bump = exp.(-(x_vals .- 0.38) .^ 2 ./ (2 * 0.14^2))
bump = bump .- bump[1] .- (bump[end] - bump[1]) .* x_vals   # barrier vanishes at both ends
amplitude = (120.0 - (50.0 + (20.0 - 50.0) * 0.38)) / bump[findmin(abs.(x_vals .- 0.38))[2]]
df = DataFrame(COORDINATE => x_vals, ENERGY => baseline .+ amplitude .* bump)

# Plot: reads only df and the constants above
rows = dropmissing(df, [COORDINATE, ENERGY])
x = rows[!, COORDINATE]
energy = rows[!, ENERGY]
E_r = energy[1]
E_p = energy[end]
E_ts, i_ts = findmax(energy)
x_ts = x[i_ts]
x_lo, x_hi = extrema(x)
span = x_hi - x_lo
e_range = E_ts - min(E_r, E_p)
E_a = round(Int, E_ts - E_r)
delta_H = round(Int, E_p - E_r)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-reaction-coordinate · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    xlabel             = COORDINATE,
    ylabel             = ENERGY,
    xlabelsize         = 18,
    ylabelsize         = 18,
    yticklabelsize     = 15,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticklabelsvisible = false,
    xticksvisible      = false,
)

# Reaction energy curve
lines!(ax, x, energy; color = IMPRINT_PALETTE[1], linewidth = 4)

# Dashed reference lines at reactant and product levels
hlines!(ax, [E_r, E_p]; color = INK_MUTED, linewidth = 1.5, linestyle = :dash)

# Axis limits: right margin for the annotations
xlims!(ax, x_lo - 0.05 * span, x_hi + 0.2 * span)
ylims!(ax, min(E_r, E_p) - 0.2 * e_range, E_ts + 0.4 * e_range)

# Labels: reactants, transition state, products
text!(ax, x_lo + 0.04 * span, E_r + 0.08 * e_range;
      text = "Reactants\n$(round(Int, E_r)) kJ/mol",
      color = INK, fontsize = 16, align = (:left, :bottom))
text!(ax, x_ts, E_ts + 0.1 * e_range;
      text = "Transition State ‡\n$(round(Int, E_ts)) kJ/mol",
      color = INK, fontsize = 16, align = (:center, :bottom))
text!(ax, x_hi + 0.02 * span, E_p + 0.08 * e_range;
      text = "Products\n$(round(Int, E_p)) kJ/mol",
      color = INK, fontsize = 16, align = (:left, :bottom))

# Activation energy: double-headed arrow from reactant level to the peak
x_ea = x_lo + 0.72 * span
arrows2d!(ax, [x_ea], [E_r], [0.0], [E_ts - E_r]; color = INK, shaftwidth = 2, tipwidth = 12, tiplength = 12)
arrows2d!(ax, [x_ea], [E_ts], [0.0], [E_r - E_ts]; color = INK, shaftwidth = 2, tipwidth = 12, tiplength = 12)
text!(ax, x_ea + 0.03 * span, (E_r + E_ts) / 2;
      text = "Eₐ = $(E_a) kJ/mol",
      color = INK, fontsize = 16, align = (:left, :center))

# Enthalpy change: double-headed arrow between reactant and product levels
x_dh = x_lo + 0.87 * span
arrows2d!(ax, [x_dh], [E_p], [0.0], [E_r - E_p]; color = INK, shaftwidth = 2, tipwidth = 12, tiplength = 12)
arrows2d!(ax, [x_dh], [E_r], [0.0], [E_p - E_r]; color = INK, shaftwidth = 2, tipwidth = 12, tiplength = 12)
text!(ax, x_dh + 0.03 * span, (E_r + E_p) / 2;
      text = "ΔH = $(delta_H) kJ/mol",
      color = INK, fontsize = 16, align = (:left, :center))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
