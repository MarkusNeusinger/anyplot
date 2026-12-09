# anyplot.ai
# heatmap-periodic-table: Periodic Table Property Heatmap
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-15

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME        = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG      = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK          = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT     = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED    = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const TILE_MISSING = THEME == "light" ? colorant"#D8D6CE" : colorant"#383834"

# Imprint palette sequential ramp for colored cells (fields stops, per theme)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
const LANTHANIDES   = 57:71   # drawn as a detached row below the main table
const ACTINIDES     = 89:103  # drawn as a second detached row
const F_BLOCK_SHIFT = 2.5     # periods 6 and 7 map to display rows 8.5 and 9.5
const TILE_HALF     = 0.45    # half the side of a tile, leaving a 0.10 gap between tiles

# Relative luminance of a colour (sRGB, WCAG)
function relative_luminance(c)
    lin(v) = v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055)^2.4
    return 0.2126 * lin(Float64(red(c))) + 0.7152 * lin(Float64(green(c))) + 0.0722 * lin(Float64(blue(c)))
end

# Columns: set these to your table's column names
const SYMBOL = "Symbol"                                  # role: symbol
const NUMBER = "Atomic number"                           # role: atomic_number
const GROUP  = "Group"                                   # role: group
const PERIOD = "Period"                                  # role: period
const EN     = "Electronegativity (Pauling scale)"       # role: value

# Data: replace this block with your own table, for example df = CSV.read("elements.csv", DataFrame)
# (symbol, atomic number, group column, period, Pauling electronegativity; missing = no value)
# Lanthanides and actinides sit in group columns 3-17 of periods 6 and 7
elements = [
    ("H",   1,  1, 1, 2.20), ("He",  2, 18, 1, missing),
    ("Li",  3,  1, 2, 0.98), ("Be",  4,  2, 2, 1.57),
    ("B",   5, 13, 2, 2.04), ("C",   6, 14, 2, 2.55),
    ("N",   7, 15, 2, 3.04), ("O",   8, 16, 2, 3.44),
    ("F",   9, 17, 2, 3.98), ("Ne", 10, 18, 2, missing),
    ("Na", 11,  1, 3, 0.93), ("Mg", 12,  2, 3, 1.31),
    ("Al", 13, 13, 3, 1.61), ("Si", 14, 14, 3, 1.90),
    ("P",  15, 15, 3, 2.19), ("S",  16, 16, 3, 2.58),
    ("Cl", 17, 17, 3, 3.16), ("Ar", 18, 18, 3, missing),
    ("K",  19,  1, 4, 0.82), ("Ca", 20,  2, 4, 1.00),
    ("Sc", 21,  3, 4, 1.36), ("Ti", 22,  4, 4, 1.54),
    ("V",  23,  5, 4, 1.63), ("Cr", 24,  6, 4, 1.66),
    ("Mn", 25,  7, 4, 1.55), ("Fe", 26,  8, 4, 1.83),
    ("Co", 27,  9, 4, 1.88), ("Ni", 28, 10, 4, 1.91),
    ("Cu", 29, 11, 4, 1.90), ("Zn", 30, 12, 4, 1.65),
    ("Ga", 31, 13, 4, 1.81), ("Ge", 32, 14, 4, 2.01),
    ("As", 33, 15, 4, 2.18), ("Se", 34, 16, 4, 2.55),
    ("Br", 35, 17, 4, 2.96), ("Kr", 36, 18, 4, 3.00),
    ("Rb", 37,  1, 5, 0.82), ("Sr", 38,  2, 5, 0.95),
    ("Y",  39,  3, 5, 1.22), ("Zr", 40,  4, 5, 1.33),
    ("Nb", 41,  5, 5, 1.60), ("Mo", 42,  6, 5, 2.16),
    ("Tc", 43,  7, 5, 1.90), ("Ru", 44,  8, 5, 2.20),
    ("Rh", 45,  9, 5, 2.28), ("Pd", 46, 10, 5, 2.20),
    ("Ag", 47, 11, 5, 1.93), ("Cd", 48, 12, 5, 1.69),
    ("In", 49, 13, 5, 1.78), ("Sn", 50, 14, 5, 1.96),
    ("Sb", 51, 15, 5, 2.05), ("Te", 52, 16, 5, 2.10),
    ("I",  53, 17, 5, 2.66), ("Xe", 54, 18, 5, 2.60),
    ("Cs", 55,  1, 6, 0.79), ("Ba", 56,  2, 6, 0.89),
    ("La", 57,  3, 6, 1.10), ("Ce", 58,  4, 6, 1.12),
    ("Pr", 59,  5, 6, 1.13), ("Nd", 60,  6, 6, 1.14),
    ("Pm", 61,  7, 6, missing), ("Sm", 62,  8, 6, 1.17),
    ("Eu", 63,  9, 6, missing), ("Gd", 64, 10, 6, 1.20),
    ("Tb", 65, 11, 6, missing), ("Dy", 66, 12, 6, 1.22),
    ("Ho", 67, 13, 6, 1.23), ("Er", 68, 14, 6, 1.24),
    ("Tm", 69, 15, 6, 1.25), ("Yb", 70, 16, 6, missing),
    ("Lu", 71, 17, 6, 1.27),
    ("Hf", 72,  4, 6, 1.30), ("Ta", 73,  5, 6, 1.50),
    ("W",  74,  6, 6, 2.36), ("Re", 75,  7, 6, 1.90),
    ("Os", 76,  8, 6, 2.20), ("Ir", 77,  9, 6, 2.20),
    ("Pt", 78, 10, 6, 2.28), ("Au", 79, 11, 6, 2.54),
    ("Hg", 80, 12, 6, 2.00), ("Tl", 81, 13, 6, 1.62),
    ("Pb", 82, 14, 6, 2.33), ("Bi", 83, 15, 6, 2.02),
    ("Po", 84, 16, 6, 2.00), ("At", 85, 17, 6, 2.20),
    ("Rn", 86, 18, 6, missing),
    ("Fr", 87,  1, 7, 0.70), ("Ra", 88,  2, 7, 0.89),
    ("Ac", 89,  3, 7, 1.10), ("Th", 90,  4, 7, 1.30),
    ("Pa", 91,  5, 7, 1.50), ("U",  92,  6, 7, 1.38),
    ("Np", 93,  7, 7, 1.36), ("Pu", 94,  8, 7, 1.28),
    ("Am", 95,  9, 7, 1.30), ("Cm", 96, 10, 7, 1.30),
    ("Bk", 97, 11, 7, 1.30), ("Cf", 98, 12, 7, 1.30),
    ("Es", 99, 13, 7, 1.30), ("Fm", 100, 14, 7, 1.30),
    ("Md", 101, 15, 7, 1.30), ("No", 102, 16, 7, 1.30),
    ("Lr", 103, 17, 7, missing),
    ("Rf", 104,  4, 7, missing), ("Db", 105,  5, 7, missing),
    ("Sg", 106,  6, 7, missing), ("Bh", 107,  7, 7, missing),
    ("Hs", 108,  8, 7, missing), ("Mt", 109,  9, 7, missing),
    ("Ds", 110, 10, 7, missing), ("Rg", 111, 11, 7, missing),
    ("Cn", 112, 12, 7, missing), ("Nh", 113, 13, 7, missing),
    ("Fl", 114, 14, 7, missing), ("Mc", 115, 15, 7, missing),
    ("Lv", 116, 16, 7, missing), ("Ts", 117, 17, 7, missing),
    ("Og", 118, 18, 7, missing),
]
df = DataFrame(
    SYMBOL => [e[1] for e in elements],
    NUMBER => [e[2] for e in elements],
    GROUP => [e[3] for e in elements],
    PERIOD => [e[4] for e in elements],
    EN => [e[5] for e in elements],
)

# Plot: reads only df and the constants above
numbers = df[!, NUMBER]
in_f_block = [coalesce(z in LANTHANIDES, false) || coalesce(z in ACTINIDES, false) for z in numbers]
rows = [f ? p + F_BLOCK_SHIFT : Float64(p) for (f, p) in zip(in_f_block, df[!, PERIOD])]
flip_top = maximum(rows) + 1.0               # period 1 at the top
ys = flip_top .- rows
xs = Float64.(df[!, GROUP])

known = collect(skipmissing(df[!, EN]))
en_min, en_max = extrema(known)
tile_colors = [
    ismissing(v) ? TILE_MISSING : get(ANYPLOT_SEQ_FIELDS, (v - en_min) / (en_max - en_min))
    for v in df[!, EN]
]
ink_for(c) = relative_luminance(c) > 0.21 ? colorant"#1A1A17" : colorant"#F0EFE8"

hi = argmax(coalesce.(df[!, EN], -Inf))
lo = argmin(coalesce.(df[!, EN], Inf))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = 16,
)

ax = Axis(
    fig[1, 1];
    title               = "heatmap-periodic-table · julia · makie · anyplot.ai",
    titlesize           = 26,
    titlecolor          = INK,
    subtitle            = "$(df[hi, EN]) at $(df[hi, SYMBOL]) is the highest, $(df[lo, EN]) at $(df[lo, SYMBOL]) the lowest; grey tiles have no value",
    subtitlesize        = 15,
    subtitlecolor       = INK_SOFT,
    backgroundcolor     = PAGE_BG,
    aspect              = DataAspect(),
    xticksvisible       = false,
    yticksvisible       = false,
    xticklabelsvisible  = false,
    yticklabelsvisible  = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
)

xlims!(ax, minimum(xs) - 0.5, maximum(xs) + 0.5)
ylims!(ax, minimum(ys) - 1.0, maximum(ys) + 0.6)

for (i, v) in enumerate(df[!, EN])
    x, y, c = xs[i], ys[i], tile_colors[i]
    ink = ismissing(v) ? INK_MUTED : ink_for(c)
    poly!(ax, Rect2f(x - TILE_HALF, y - TILE_HALF, 2 * TILE_HALF, 2 * TILE_HALF);
          color = c, strokecolor = ismissing(v) ? INK_MUTED : c, strokewidth = ismissing(v) ? 1.0 : 0.0)
    text!(ax, x - 0.37, y + 0.36; text = string(numbers[i]), fontsize = 11, color = ink, align = (:left, :top))
    text!(ax, x, y - 0.07; text = df[i, SYMBOL], fontsize = 22, font = :bold, color = ink, align = (:center, :center))
end

# F-block pointer tiles: the empty slot after the group-2 tile of periods 6 and 7
f_group = any(in_f_block) ? minimum(xs[in_f_block]) : 0.0
for p in unique(df[in_f_block, PERIOD])
    y = flip_top - p
    poly!(ax, Rect2f(f_group - TILE_HALF, y - TILE_HALF, 2 * TILE_HALF, 2 * TILE_HALF);
          color = TILE_MISSING, strokecolor = INK_MUTED, strokewidth = 1.0)
    text!(ax, f_group, y - 0.1; text = "*", fontsize = 26, color = INK_MUTED, align = (:center, :center))
end

# Series labels beside the detached rows
for (name, rng) in (("* Ln", LANTHANIDES), ("* An", ACTINIDES))
    first_row = findfirst(z -> coalesce(z in rng, false), numbers)
    isnothing(first_row) && continue
    text!(ax, f_group - 1.0, ys[first_row]; text = name, fontsize = 16, color = INK_SOFT, align = (:center, :center))
end

Colorbar(fig[1, 2];
    colormap       = ANYPLOT_SEQ_FIELDS,
    limits         = (en_min, en_max),
    label          = EN,
    labelcolor     = INK,
    labelsize      = 18,
    tickcolor      = INK_SOFT,
    ticklabelcolor = INK_SOFT,
    ticklabelsize  = 15,
    width          = 28,
    height         = Relative(0.7),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
