# anyplot.ai
# energy-level-atomic: Atomic Energy Level Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-28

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
const RYDBERG_EV     = 13.6
const HC_EV_NM       = 1240.0
const IONIZATION_EV  = 0.0
const REGION_EDGES   = [400.0, 700.0]                     # nm: UV | visible | IR
const REGION_NAMES   = ["Ultraviolet", "Visible", "Infrared"]

# Columns: set these to your table's column names
const LEVEL         = "Level"                  # role: level
const ENERGY        = "Energy (eV)"            # role: energy
const TRANSITION_TO = "Transition to"          # role: transition_to
const WAVELENGTH    = "Wavelength (nm)"        # role: wavelength

# Data: replace this block with your own table, for example df = CSV.read("levels.csv", DataFrame)
# One row per level, repeated once per transition that starts at it
emissions = [(2, 1), (3, 1), (4, 1), (3, 2), (4, 2), (5, 2), (4, 3), (5, 3)]
rows_from = Int[]
rows_to   = Union{Missing, Int}[]
for n in 1:6
    targets = [lo for (hi, lo) in emissions if hi == n]
    for lo in (isempty(targets) ? [missing] : targets)
        push!(rows_from, n)
        push!(rows_to, lo)
    end
end
df = DataFrame(
    LEVEL         => ["n = $n" for n in rows_from],
    ENERGY        => [-RYDBERG_EV / n^2 for n in rows_from],
    TRANSITION_TO => [ismissing(lo) ? missing : "n = $lo" for lo in rows_to],
    WAVELENGTH    => [ismissing(lo) ? missing : HC_EV_NM / (RYDBERG_EV * (1 / lo^2 - 1 / n^2))
                      for (n, lo) in zip(rows_from, rows_to)],
)

# Plot: reads only df and the constants above
level_rows  = unique(dropmissing(df, [LEVEL, ENERGY]), LEVEL)
level_rows  = level_rows[sortperm(level_rows[!, ENERGY]), :]
level_names = level_rows[!, LEVEL]
energies    = level_rows[!, ENERGY]
# Display position grows with rank, so the converging upper levels stay readable
level_y      = Float64.(eachindex(level_names))
level_pos    = Dict(zip(level_names, level_y))
ionization_y = length(level_names) + 0.9
ytick_pos    = [level_y; ionization_y]
ytick_labels = [@sprintf("%.2f", e) for e in energies]
push!(ytick_labels, @sprintf("%g", IONIZATION_EV))

# Transitions, ordered by target then source level; colored by spectral region
trans = dropmissing(df, [TRANSITION_TO, WAVELENGTH])
trans = trans[[haskey(level_pos, a) && haskey(level_pos, b)
               for (a, b) in zip(trans[!, LEVEL], trans[!, TRANSITION_TO])], :]
trans = trans[sortperm(collect(zip([level_pos[t] for t in trans[!, TRANSITION_TO]],
                                    [level_pos[l] for l in trans[!, LEVEL]]))), :]
region      = [searchsortedlast(REGION_EDGES, w) + 1 for w in trans[!, WAVELENGTH]]
regions     = unique(region)
region_rank = [findfirst(==(r), regions) for r in region]

# Schematic horizontal layout: arrows of one region sit together
x_line_start = 0.06
x_line_end   = 0.90
x_label      = 0.92
arrow_dx     = 0.085
arrow_x      = [x_line_start + 0.05 + arrow_dx * (i - 1) + 0.04 * (region_rank[i] - 1)
                for i in 1:nrow(trans)]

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
    ylabel              = ENERGY,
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
for (name, y) in zip(level_names, level_y)
    lines!(ax, [x_line_start, x_line_end], [y, y]; color = INK_SOFT, linewidth = 2.6)
    text!(ax, x_label, y; text = name, color = INK, fontsize = 16, align = (:left, :center))
end

# Ionization limit (0 eV), dashed to tell it apart from the levels
lines!(ax, [x_line_start, x_line_end], [ionization_y, ionization_y];
       color = INK_MUTED, linewidth = 2.0, linestyle = :dash)
text!(ax, x_label, ionization_y; text = "n = ∞ (ionized)", color = INK_MUTED,
      fontsize = 16, align = (:left, :center))

# Emission arrows, colored by spectral region, with wavelength labels
for i in 1:nrow(trans)
    color = IMPRINT_PALETTE[region_rank[i]]
    y_from, y_to = level_pos[trans[i, LEVEL]], level_pos[trans[i, TRANSITION_TO]]
    arrows2d!(ax, [arrow_x[i]], [y_from], [0.0], [y_to - y_from];
              color = color, shaftwidth = 3.2, tipwidth = 15, tiplength = 16)
    text!(ax, arrow_x[i] + 0.02, (y_from + y_to) / 2 + 0.2;
          text = @sprintf("%d nm", round(Int, trans[i, WAVELENGTH])),
          color = color, fontsize = 15, align = (:left, :center))
end

# Region legend
Legend(fig[1, 1],
       [LineElement(color = IMPRINT_PALETTE[i], linewidth = 4) for i in eachindex(regions)],
       REGION_NAMES[regions];
       tellwidth = false, tellheight = false,
       halign = :center, valign = :bottom, orientation = :horizontal,
       framevisible = false, labelcolor = INK, labelsize = 16, padding = (0, 0, 8, 8))

xlims!(ax, 0.0, 1.08)
ylims!(ax, 0.3, ionization_y + 0.5)

save("plot-$(THEME).png", fig; px_per_unit = 2)
