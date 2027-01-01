# anyplot.ai
# chessboard-pieces: Chess Board with Pieces for Position Diagrams
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND       = colorant"#009E73"  # Imprint palette position 1 — brand green

# Board squares blended from approved tokens (page background + brand green)
# so the checkerboard reads as a felt/wood board without an invented hue.
const LIGHT_SQUARE = THEME == "light" ? weighted_color_mean(0.6, PAGE_BG, colorant"#FFFDF6") : colorant"#C9C7BC"
const DARK_SQUARE  = THEME == "light" ? weighted_color_mean(0.65, PAGE_BG, BRAND) : colorant"#5F9A84"

# Piece identity (white vs. black) is the data here, so — like the Imprint
# categorical colors — it stays fixed across themes; only the board and
# chrome adapt. Each fill gets an opposite-polarity stroke so a piece reads
# against either square shade.
const PIECE_LIGHT = colorant"#FFFDF6"
const PIECE_DARK  = colorant"#1A1A17"

# --- Constants ----------------------------------------------------------------
const FILES = collect('a':'h')
const RANKS = collect(1:8)
# Solid glyphs for both colors; the color of a piece comes from fill + contour.
const PIECE_GLYPHS = Dict(
    'k' => "♚", 'q' => "♛", 'r' => "♜", 'b' => "♝", 'n' => "♞", 'p' => "♟",
)

# Columns: set these to your table's column names
const SQUARE = "Square"  # role: square
const PIECE  = "Piece"   # role: piece

# Data: replace this block with your own table, for example df = CSV.read("position.csv", DataFrame)
# Scholar's Mate, final position: 1. e4 e5  2. Bc4 Nc6  3. Qh5 Nf6??  4. Qxf7#
position = [
    "a1" => 'R', "b1" => 'N', "c1" => 'B', "e1" => 'K', "c4" => 'B',
    "g1" => 'N', "h1" => 'R', "f7" => 'Q',
    "a2" => 'P', "b2" => 'P', "c2" => 'P', "d2" => 'P', "e4" => 'P',
    "f2" => 'P', "g2" => 'P', "h2" => 'P',
    "a8" => 'r', "c6" => 'n', "c8" => 'b', "d8" => 'q', "e8" => 'k',
    "f8" => 'b', "f6" => 'n', "h8" => 'r',
    "a7" => 'p', "b7" => 'p', "c7" => 'p', "d7" => 'p', "e5" => 'p',
    "g7" => 'p', "h7" => 'p',
]
df = DataFrame(SQUARE => first.(position), PIECE => last.(position))

# Plot: reads only df and the constants above
nfiles = length(FILES)
nranks = length(RANKS)

# 8x8 checkerboard matrix: a1 is dark, h1 is light (standard orientation)
square_shade = [isodd(col + row) ? 1.0 : 0.0 for row in 1:nranks, col in 1:nfiles]

fig = Figure(
    size            = (1200, 1200),
    backgroundcolor = PAGE_BG,
    figure_padding  = (24, 24, 12, 24),
)

title = "chessboard-pieces · julia · makie · anyplot.ai"
n = length(title)
ratio = n > 67 ? 67 / n : 1.0

ax = Axis(
    fig[1, 1];
    title           = title,
    titlesize       = round(Int, 24 * ratio),
    titlecolor      = INK,
    aspect          = DataAspect(),
    backgroundcolor = PAGE_BG,
    xticks          = ((1:nfiles) .- 0.5, string.(FILES)),
    yticks          = ((1:nranks) .- 0.5, string.(RANKS)),
    xticklabelsize  = 20,
    yticklabelsize  = 20,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xticksvisible     = false,
    yticksvisible     = false,
    xgridvisible      = false,
    ygridvisible      = false,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinevisible = false,
)
xlims!(ax, 0, nfiles)
ylims!(ax, 0, nranks)

heatmap!(ax, (1:nfiles) .- 0.5, (1:nranks) .- 0.5, square_shade';
    colormap = [DARK_SQUARE, LIGHT_SQUARE])
lines!(ax, [0, nfiles, nfiles, 0, 0], [0, 0, nranks, nranks, 0]; color = INK_SOFT, linewidth = 2)

for row in eachrow(sort(df, SQUARE))
    piece = row[PIECE]
    col = findfirst(==(row[SQUARE][1]), FILES)
    rank = parse(Int, row[SQUARE][2:end])
    is_white = isuppercase(piece)
    fill_color    = is_white ? PIECE_LIGHT : PIECE_DARK
    contour_color = is_white ? PIECE_DARK : PIECE_LIGHT
    glyph = PIECE_GLYPHS[lowercase(piece)]
    # Contour layer: a stroke is centered on the glyph edge, so it is drawn
    # first and the fill layer on top hides its inner half, leaving the
    # contour outside the edge and the body uncovered.
    text!(ax, col - 0.5, rank - 0.5;
        text        = glyph,
        fontsize    = 76,
        font        = "DejaVu Sans",
        color       = contour_color,
        strokecolor = contour_color,
        strokewidth = 3,
        align       = (:center, :center))
    text!(ax, col - 0.5, rank - 0.5;
        text        = glyph,
        fontsize    = 76,
        font        = "DejaVu Sans",
        color       = fill_color,
        align       = (:center, :center))
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
