# anyplot.ai
# map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Updated: 2026-12-28

using CairoMakie
using ColorSchemes
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for colored cells (fields stops), per theme.
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])
const LABEL_DARK  = colorant"#1A1A17"
const LABEL_LIGHT = colorant"#FAF8F1"

# Columns: set these to your table's column names
const REGION = "Country"                         # role: region
const VALUE  = "Renewable electricity share (%)" # role: value
const ROW    = "Grid row"                        # role: row
const COL    = "Grid column"                     # role: col

# Data: replace this block with your own table, for example df = CSV.read("regions.csv", DataFrame)
Random.seed!(42)
codes = [
    "IS", "NO", "SE", "FI",
    "IE", "UK", "DK", "EE",
    "NL", "DE", "CZ", "PL", "LV",
    "BE", "FR", "CH", "AT", "SK", "LT",
    "PT", "ES", "IT", "HU", "RO",
    "HR", "GR", "BG",
]
base_renewable_pct = [
    100.0, 98.0, 75.0, 55.0,
    40.0, 43.0, 65.0, 25.0,
    33.0, 46.0, 18.0, 17.0, 45.0,
    25.0, 27.0, 75.0, 78.0, 20.0, 30.0,
    61.0, 42.0, 35.0, 15.0, 42.0,
    40.0, 30.0, 20.0,
]
df = DataFrame(
    REGION => codes,
    VALUE => clamp.(
        round.(base_renewable_pct .+ (rand(length(codes)) .- 0.5) .* 6, digits = 1),
        0.0, 100.0,
    ),
    # row 0 = north, col 0 = west
    ROW => [
        0, 0, 0, 0,
        1, 1, 1, 1,
        2, 2, 2, 2, 2,
        3, 3, 3, 3, 3, 3,
        4, 4, 4, 4, 4,
        5, 5, 5,
    ],
    COL => [
        0, 3, 4, 5,
        0, 1, 4, 6,
        1, 3, 4, 5, 6,
        1, 2, 3, 4, 5, 6,
        0, 1, 3, 4, 5,
        3, 5, 6,
    ],
)

# Plot: reads only df and the constants above
regions = string.(df[!, REGION])
values = df[!, VALUE]
rows = df[!, ROW]
cols = df[!, COL]

n_cols = maximum(cols) + 1
n_rows = maximum(rows) + 1
value_min, value_max = extrema(skipmissing(values))
norm_values = (values .- value_min) ./ (value_max - value_min)
tile_colors = [get(ANYPLOT_SEQ_FIELDS, t) for t in norm_values]

tile_gap = 0.05
tile_rects = [
    Rect2f(c + tile_gap, -(r + 1 - tile_gap), 1 - 2tile_gap, 1 - 2tile_gap)
    for (r, c) in zip(rows, cols)
]
label_positions = [Point2f(c + 0.5, -(r + 0.5)) for (r, c) in zip(rows, cols)]
# Label ink switches with the tile's lightness so the code stays legible on every tile
label_colors = [Colors.Lab(tc).l > 55 ? LABEL_DARK : LABEL_LIGHT for tc in tile_colors]

# Highlight the highest and lowest tile so the gradient has a focal point
max_idx = argmax(values)
min_idx = argmin(values)
stroke_colors = fill(PAGE_BG, length(tile_rects))
stroke_widths = fill(5.0, length(tile_rects))
stroke_colors[[max_idx, min_idx]] .= INK
stroke_widths[[max_idx, min_idx]] .= 6.0

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "map-tilegrid · julia · makie · anyplot.ai",
    titlesize       = 26,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -0.3, n_cols + 0.3)
ylims!(ax, -(n_rows + 0.3), 0.3)

poly!(ax, tile_rects; color = tile_colors, strokecolor = stroke_colors, strokewidth = stroke_widths)
text!(
    ax, label_positions;
    text     = regions,
    align    = (:center, :center),
    fontsize = 20,
    font     = :bold,
    color    = label_colors,
)
text!(
    ax, Point2f(n_cols / 2, 0.15);
    text     = "Highest: $(regions[max_idx]) ($(values[max_idx])%)   ·   Lowest: $(regions[min_idx]) ($(values[min_idx])%)",
    align    = (:center, :center),
    fontsize = 16,
    color    = INK_SOFT,
)

Colorbar(
    fig[2, 1];
    colormap       = ANYPLOT_SEQ_FIELDS,
    limits         = (value_min, value_max),
    vertical       = false,
    flipaxis       = false,
    label          = VALUE,
    labelcolor     = INK,
    labelsize      = 17,
    ticklabelsize  = 15,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    height         = 40,
)
rowsize!(fig.layout, 1, Relative(0.88))
rowgap!(fig.layout, 18)

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
