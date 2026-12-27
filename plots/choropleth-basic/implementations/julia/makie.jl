# anyplot.ai
# choropleth-basic: Choropleth Map with Regional Coloring
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 78/100 | Updated: 2026-12-27

using CairoMakie
using Colors
using ColorSchemes
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const MUTED    = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint sequential ramp (fields stops: colored cells fill the plot)
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const STATE  = "State"                              # role: region
const COL    = "Tile column"                        # role: position (x)
const ROW    = "Tile row"                           # role: position (y)
const REGION = "Census region"                      # role: group
const SHARE  = "Households with broadband (%)"      # role: value

# Data: replace this block with your own table, for example df = CSV.read("states.csv", DataFrame)
# Illustrative values, not sourced statistics. No geographic-projection or
# boundary data is available in this runtime, so states sit on a schematic
# tile grid placed by approximate geography.
Random.seed!(42)
tiles = [
    ("AK", 0, 0, "West"), ("ME", 11, 0, "Northeast"),
    ("WA", 1, 1, "West"), ("ID", 2, 1, "West"), ("MT", 3, 1, "West"), ("ND", 4, 1, "Midwest"),
    ("MN", 5, 1, "Midwest"), ("WI", 6, 1, "Midwest"), ("MI", 7, 1, "Midwest"), ("NY", 9, 1, "Northeast"),
    ("VT", 10, 1, "Northeast"), ("NH", 11, 1, "Northeast"),
    ("OR", 1, 2, "West"), ("NV", 2, 2, "West"), ("WY", 3, 2, "West"), ("SD", 4, 2, "Midwest"),
    ("IA", 5, 2, "Midwest"), ("IL", 6, 2, "Midwest"), ("IN", 7, 2, "Midwest"), ("OH", 8, 2, "Midwest"),
    ("PA", 9, 2, "Northeast"), ("MA", 10, 2, "Northeast"), ("RI", 11, 2, "Northeast"),
    ("CA", 1, 3, "West"), ("UT", 2, 3, "West"), ("CO", 3, 3, "West"), ("NE", 4, 3, "Midwest"),
    ("MO", 5, 3, "Midwest"), ("KY", 6, 3, "South"), ("WV", 7, 3, "South"), ("VA", 8, 3, "South"),
    ("MD", 9, 3, "South"), ("NJ", 10, 3, "Northeast"), ("CT", 11, 3, "Northeast"),
    ("AZ", 2, 4, "West"), ("NM", 3, 4, "West"), ("KS", 4, 4, "Midwest"), ("AR", 5, 4, "South"),
    ("TN", 6, 4, "South"), ("NC", 7, 4, "South"), ("SC", 8, 4, "South"), ("DE", 9, 4, "South"),
    ("TX", 3, 5, "South"), ("OK", 4, 5, "South"), ("LA", 5, 5, "South"), ("MS", 6, 5, "South"),
    ("AL", 7, 5, "South"), ("GA", 8, 5, "South"),
    ("FL", 8, 6, "South"),
    ("HI", 0, 7, "West"),
]
# Regional baselines (Northeast and the West Coast lead, the Deep South trails)
baseline = Dict("Northeast" => 89.0, "West" => 88.0, "Midwest" => 85.0, "South" => 82.0)
laggards = Set(["MS", "AR", "AL", "LA", "WV", "NM", "KY"])
leaders  = Set(["WA", "CO", "UT", "MA", "NJ", "CT", "MD", "NH"])
shares = Union{Missing, Float64}[]
for (s, _, _, r) in tiles
    bias = s in laggards ? -5.0 : (s in leaders ? 3.5 : 0.0)
    value = round(baseline[r] + bias + 2.0 * randn(), digits = 1)
    # A few states have not reported yet: shown as gray "no data" tiles
    push!(shares, s in ("MT", "SD", "WY") ? missing : value)
end
df = DataFrame(
    STATE  => [t[1] for t in tiles],
    COL    => [t[2] for t in tiles],
    ROW    => [t[3] for t in tiles],
    REGION => [t[4] for t in tiles],
    SHARE  => shares,
)

# Plot
vmin, vmax = extrema(skipmissing(df[!, SHARE]))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "choropleth-basic · julia · makie · anyplot.ai",
    titlesize       = 22,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

tile = 0.9  # tile side; the gap reads as seams between states

for r in eachrow(df)
    x, y = Float64(r[COL]), -Float64(r[ROW])
    v = r[SHARE]
    fill_color = ismissing(v) ? MUTED : IMPRINT_SEQ[(v - vmin) / (vmax - vmin)]
    # Label ink follows the tile's own lightness, so it reads on every fill
    dark_tile = Gray(fill_color).val < 0.45
    label_color = dark_tile ? colorant"#FAF8F1" : colorant"#1A1A17"
    poly!(ax, Rect2f(x - tile / 2, y - tile / 2, tile, tile);
          color = fill_color, strokewidth = 2, strokecolor = PAGE_BG)
    text!(ax, Point2f(x, y); text = r[STATE], align = (:center, :center),
          fontsize = 16, color = label_color)
end

Colorbar(fig[1, 2];
    limits         = (vmin, vmax),
    colormap       = IMPRINT_SEQ,
    label          = SHARE,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    labelsize      = 18,
    ticklabelsize  = 16,
    width          = 24,
)
# Legend for the gray tiles
Legend(fig[2, 1:2], [PolyElement(color = MUTED)], ["No data reported"];
    orientation = :horizontal, framevisible = false, labelcolor = INK_SOFT, labelsize = 16)
colgap!(fig.layout, 20)
rowgap!(fig.layout, 8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
