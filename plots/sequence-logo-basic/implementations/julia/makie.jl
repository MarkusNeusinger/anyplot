# anyplot.ai
# sequence-logo-basic: Sequence Logo for Motif Visualization
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens — Imprint palette, theme-adaptive chrome
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# DNA letter colors — Imprint palette semantic exception (bioinformatics convention)
# Letters outside A/C/G/T take the Imprint categorical order
const IMPRINT_FALLBACK = [colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233", colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314"]
const DNA_COLORS = Dict(
    "A" => colorant"#009E73",  # Imprint position 1 — brand green
    "C" => colorant"#4467A3",  # Imprint position 3 — blue
    "G" => colorant"#BD8233",  # Imprint position 4 — ochre
    "T" => colorant"#AE3030",  # Imprint position 5 — matte red
)

# Columns: set these to your table's column names
const POSITION  = "Position"   # role: position
const LETTER    = "Letter"     # role: letter
const FREQUENCY = "Frequency"  # role: frequency

# Data: TATA-box binding-site motif, 10 positions; replace with your own table
motif = [
    [0.10, 0.10, 0.10, 0.70],   # 1  — T-dominant
    [0.80, 0.05, 0.10, 0.05],   # 2  — A-dominant
    [0.05, 0.05, 0.10, 0.80],   # 3  — T-dominant
    [0.75, 0.10, 0.05, 0.10],   # 4  — A-dominant
    [0.60, 0.15, 0.15, 0.10],   # 5  — A-dominant
    [0.65, 0.10, 0.15, 0.10],   # 6  — A-dominant
    [0.15, 0.30, 0.30, 0.25],   # 7  — mixed (less conserved)
    [0.05, 0.05, 0.80, 0.10],   # 8  — G-dominant
    [0.10, 0.10, 0.05, 0.75],   # 9  — T-dominant
    [0.55, 0.15, 0.20, 0.10],   # 10 — A-dominant
]
df = DataFrame(
    POSITION  => repeat(1:length(motif); inner = 4),
    LETTER    => repeat(["A", "C", "G", "T"], length(motif)),
    FREQUENCY => reduce(vcat, motif),
)

# Plot: reads only df and the constants above
rows_ok = dropmissing(df, [POSITION, LETTER, FREQUENCY])
positions = unique(rows_ok[!, POSITION])
letters = unique(rows_ok[!, LETTER])
n_letters = length(letters)

# Information content per position: IC = log2(alphabet) + Σ f·log2(f)  (bits)
ic_of(f) = log2(n_letters) + sum(x -> x > 0 ? x * log2(x) : 0.0, f)

# Stacks: height = frequency × IC, least frequent at the bottom, most frequent on top
glyph_x = Float64[]
glyph_y = Float64[]
glyph_h = Float64[]
glyph_char = Char[]
glyph_col = RGBA{Float64}[]
for pos in positions
    rows = rows_ok[rows_ok[!, POSITION] .== pos, :]
    ic = max(0.0, ic_of(rows[!, FREQUENCY]))
    y = 0.0
    for r in eachrow(sort(rows, FREQUENCY))
        h = r[FREQUENCY] * ic
        h > 0 || continue
        push!(glyph_x, pos)
        push!(glyph_y, y + h / 2)
        push!(glyph_h, h)
        push!(glyph_char, first(r[LETTER]))
        push!(glyph_col, get(DNA_COLORS, r[LETTER], IMPRINT_FALLBACK[mod1(findfirst(==(r[LETTER]), letters), length(IMPRINT_FALLBACK))]))
        y += h
    end
end

title_str  = "TATA-box Motif · sequence-logo-basic · julia · makie · anyplot.ai"
title_size = max(12, round(Int, 20 * min(1.0, 67.0 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = Float32(title_size),
    titlecolor         = INK,
    xlabel             = POSITION,
    ylabel             = "Information content (bits)",
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = positions,
    yticks             = 0.0:0.5:log2(n_letters),
    limits             = (minimum(positions) - 0.65, maximum(positions) + 0.65, 0.0, log2(n_letters) * 1.05),
)

# Glyphs stretched to their segment: marker size in data units. Makie centres a
# glyph's ink box on the marker position and scales the em box, so dividing the
# slot size by the letter's own ink size (in em) makes the ink fill the slot exactly.
BAR_WIDTH = 0.88
bold_font = Makie.to_font("TeX Gyre Heros Makie Bold")
ink_em(ch) = Tuple(Makie.FreeTypeAbstraction.get_extent(bold_font, ch).scale)
glyph_ink = ink_em.(glyph_char)
scatter!(ax, glyph_x, glyph_y;
         marker      = glyph_char,
         markersize  = Vec2f.(BAR_WIDTH ./ first.(glyph_ink), glyph_h ./ last.(glyph_ink)),
         markerspace = :data,
         color       = glyph_col,
         font        = bold_font)

# Legend
leg_elems = [PolyElement(color = get(DNA_COLORS, l, IMPRINT_FALLBACK[mod1(i, length(IMPRINT_FALLBACK))]), strokecolor = :transparent)
             for (i, l) in enumerate(letters)]
Legend(fig[1, 2], leg_elems, letters, "Nucleotide";
       backgroundcolor = ELEVATED_BG,
       framevisible    = true,
       framecolor      = INK_SOFT,
       labelcolor      = INK,
       titlecolor      = INK,
       labelsize       = 12,
       titlesize       = 12,
       padding         = (8, 8, 8, 8),
       rowgap          = 4)

save("plot-$(THEME).png", fig; px_per_unit = 2)
