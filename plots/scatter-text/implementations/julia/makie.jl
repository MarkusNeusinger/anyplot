# anyplot.ai
# scatter-text: Scatter Plot with Text Labels Instead of Points
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — 8 hues, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const STROKE_LUMINANCE = 0.26  # relative luminance above which a label gets an ink stroke

# Columns: set these to your table's column names
const COMPANY = "Company"                 # role: label
const GROWTH = "Revenue growth (%)"       # role: x
const MARGIN = "Profit margin (%)"        # role: y
const SECTOR = "Sector"                   # role: color

# Data: replace this block with your own table, for example df = CSV.read("companies.csv", DataFrame)
# Fictional companies positioned by revenue growth vs. profit margin —
# competitive-landscape mapping where the company name matters more than density.
Random.seed!(42)
sectors = ["Technology", "Healthcare", "Finance", "Energy"]
companies = [
    ["NovaTech", "ByteForge", "QuantumEdge", "SiliconLoop", "CloudSpire", "DataForge", "PixelWorks"],
    ["VitalCure", "BioNova", "MediSphere", "PulseCare", "GenomeWorks", "CarePoint", "TheraLink"],
    ["CapitalArc", "TrustBridge", "LedgerPeak", "FiscalCore", "AssetWave", "VaultStream", "PrimeYield"],
    ["SolarPeak", "WindForge", "HydroCore", "GeoVolt", "EcoGrid", "TerraPower", "BrightFuel"],
]
# (growth_mean, growth_std, margin_mean, margin_std) per sector; Healthcare is
# drawn tighter on purpose so one region is dense enough to need rotation and alpha.
cluster_params = [(28.0, 6.0, 18.0, 5.0), (14.0, 2.5, 24.0, 2.8), (6.0, 5.0, 22.0, 5.5), (10.0, 7.0, 10.0, 6.0)]

names = String[]
growth = Float64[]
margin = Float64[]
sector_col = String[]
for (sector, members, (gm, gs, mm, ms)) in zip(sectors, companies, cluster_params)
    for name in members
        push!(names, name)
        push!(growth, gm + gs * randn())
        push!(margin, mm + ms * randn())
        push!(sector_col, sector)
    end
end
df = DataFrame(COMPANY => names, GROWTH => growth, MARGIN => margin, SECTOR => sector_col)

# Plot: reads only df and the constants above
rows = dropmissing(df, [COMPANY, GROWTH, MARGIN, SECTOR])
groups = unique(rows[!, SECTOR])
group = [findfirst(==(s), groups) for s in rows[!, SECTOR]]
x = rows[!, GROWTH]
y = rows[!, MARGIN]
colors = IMPRINT_PALETTE[mod1.(group, length(IMPRINT_PALETTE))]

# Dense region: the group whose labels cover the smallest area gets rotation and alpha,
# per the spec's density guidance. Marks stay at their data values.
spread = [std(x[group .== g]) * std(y[group .== g]) for g in eachindex(groups)]
dense = argmin(spread)
dense_rows = findall(==(dense), group)
rotations = zeros(Float64, nrow(rows))
for (k, i) in enumerate(dense_rows)
    rotations[i] = deg2rad(isodd(k) ? -10 : 10)
end
alphas = [g == dense ? 0.82 : 1.0 for g in group]
label_colors = [RGBAf(c.r, c.g, c.b, a) for (c, a) in zip(colors, alphas)]

# The growth outlier gets a larger label and a callout
outlier = argmax(x)
fontsizes = fill(18.0, nrow(rows))
fontsizes[outlier] = 24.0

# Light, mid-luminance hues (lavender, ochre) fall below 3:1 contrast as plain
# text on the cream page, so those labels carry an ink stroke.
low_contrast = [XYZ(c).y > STROKE_LUMINANCE for c in colors]
stroke_rows = findall(low_contrast)
plain_rows = findall(.!low_contrast)

xpad = 0.12 * (maximum(x) - minimum(x))
ypad = 0.12 * (maximum(y) - minimum(y))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "scatter-text · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = GROWTH,
    ylabel             = MARGIN,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

text!(
    ax, Point2f.(x[plain_rows], y[plain_rows]);
    text = rows[plain_rows, COMPANY],
    color = label_colors[plain_rows],
    fontsize = fontsizes[plain_rows],
    rotation = rotations[plain_rows],
    font = :bold,
    align = (:center, :center),
)

text!(
    ax, Point2f.(x[stroke_rows], y[stroke_rows]);
    text = rows[stroke_rows, COMPANY],
    color = label_colors[stroke_rows],
    fontsize = fontsizes[stroke_rows],
    rotation = rotations[stroke_rows],
    font = :bold,
    align = (:center, :center),
    strokewidth = 1.0,
    strokecolor = INK,
)

# Callout for the growth outlier, beneath its label
text!(
    ax, Point2f(x[outlier], y[outlier] - 0.07 * (maximum(y) - minimum(y)));
    text = "↑ fastest-growing",
    fontsize = 11,
    font = :regular,
    color = INK_SOFT,
    align = (:center, :top),
)

xlims!(ax, minimum(x) - xpad, maximum(x) + xpad)
ylims!(ax, minimum(y) - 1.5 * ypad, maximum(y) + ypad)

legend_elements = [PolyElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor = :transparent) for i in eachindex(groups)]
Legend(
    fig[1, 2], legend_elements, groups, SECTOR;
    framevisible = false,
    labelcolor = INK_SOFT,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
)
colsize!(fig.layout, 1, Relative(0.85))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
