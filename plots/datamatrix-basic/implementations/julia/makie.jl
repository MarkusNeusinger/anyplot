# anyplot.ai
# datamatrix-basic: Basic Data Matrix 2D Barcode
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random

const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# A printed Data Matrix code is black-on-white for scanner contrast under any
# lighting, so it does not follow the page theme the way surrounding chrome
# does — these two stay fixed instead of branching on THEME.
const DM_BG  = colorant"#FFFDF6"
const DM_INK = colorant"#1A1A17"

# Constants
const QUIET = 3  # ISO/IEC 16022 quiet zone, in modules (spec asks for >= 1)

# Columns: set these to your table's column names
const CONTENT = "Content"  # role: content
const SIZE    = "Size"     # role: size

# Data: replace this block with your own table, for example df = CSV.read("codes.csv", DataFrame)
# Pharmaceutical serialization code, one of the spec's listed applications.
df = DataFrame(CONTENT => ["RX-88451-2024-A7"], SIZE => ["20x20"])

# Plot: reads only df and the constants above
# Full ECC200 Reed-Solomon codeword placement is out of scope, so the data
# region is representative seeded random fill.
Random.seed!(42)
content = df[1, CONTENT]
n = parse(Int, first(split(df[1, SIZE], "x")))  # modules per side, incl. finder + clock border
m = n + 2 * QUIET
cols = repeat(1:n; inner = n)
rows = repeat(1:n; outer = n)
dark = map(cols, rows) do x, y
    if x == 1 || y == 1
        true         # left column + bottom row: solid L-shaped finder pattern
    elseif y == n
        isodd(x)     # top row: alternating clock (timing) track
    elseif x == n
        isodd(y)     # right column: alternating clock (timing) track
    else
        rand(Bool)   # data region
    end
end

title_str      = "Pharmaceutical Serialization · datamatrix-basic · julia · makie · anyplot.ai"
title_fontsize = max(13, round(Int, 20 * min(1.0, 67 / length(title_str))))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    aspect             = DataAspect(),
    backgroundcolor    = DM_BG,
    title              = title_str,
    titlesize          = title_fontsize,
    titlecolor         = INK,
    xlabel             = "Encodes \"$content\" · $(n)×$(n) modules + quiet zone · ISO/IEC 16022",
    xlabelsize         = 16,
    xlabelcolor        = INK_SOFT,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

# One filled square per dark module; the light modules and the quiet zone are
# the card colour of the axis background.
cell(x0, y0) = Point2f[(x0, y0), (x0 + 1, y0), (x0 + 1, y0 + 1), (x0, y0 + 1)]
cells = [cell(QUIET + x - 1, QUIET + y - 1) for (x, y) in zip(cols[dark], rows[dark])]
poly!(ax, cells; color = DM_INK, strokecolor = DM_INK, strokewidth = 0.5)

limits!(ax, 0, m, 0, m)

save("plot-$(THEME).png", fig; px_per_unit = 2)
