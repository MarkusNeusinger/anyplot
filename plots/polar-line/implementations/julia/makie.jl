# anyplot.ai
# polar-line: Polar Line Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MONTH = "Month"                                    # role: theta
const ZONES = ["Tropical", "Temperate", "Arid"]          # role: radius

# Data
# Average monthly rainfall (mm) across three climate zones — a seasonal cycle
Random.seed!(42)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
months = 0:11

tropical = max.(180 .+ 60 .* sin.(2pi .* (months .- 3) ./ 12) .+ 8 .* randn(12), 5.0)
temperate = max.(90 .+ 40 .* sin.(2pi .* (months .- 9) ./ 12) .+ 6 .* randn(12), 5.0)
arid = max.(25 .+ 15 .* sin.(2pi .* months ./ 12) .+ 3 .* randn(12), 2.0)

df = DataFrame(MONTH => month_labels, ZONES[1] => tropical, ZONES[2] => temperate, ZONES[3] => arid)

# Plot
month_names = df[!, MONTH]
n_months = length(month_names)
theta = (0:(n_months - 1)) ./ n_months .* 2pi
theta_closed = vcat(theta, 2pi)  # wrap December back to January to close each loop
series = [coalesce.(df[!, z], NaN) for z in ZONES]
series_closed = [vcat(r, r[1]) for r in series]

rmax = ceil(maximum(maximum(skipmissing(df[!, z])) for z in ZONES) / 50) * 50 # outer ring, a whole tick step above the data
peak_idx = argmax(series[1])  # the first series carries the story: its wet-season peak
peak_theta = theta[peak_idx]
peak_r = series[1][peak_idx]

fig = Figure(size = (1200, 1200), backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    theta_0 = pi / 2,                  # January at the top
    direction = 1,                     # months advance counter-clockwise
    title = "Monthly Rainfall by Climate Zone · polar-line · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    thetaticks = (theta, month_names),
    thetaticklabelsize = 14,
    thetaticklabelcolor = INK_SOFT,
    rlimits = (0, rmax),
    rticks = 50:50:(rmax - 50),       # no tick at the centre or on the outer spine: no label under data or the spine
    rtickformat = values -> ["$(round(Int, v)) mm" for v in values],
    rtickangle = pi / 12,               # offset from the January spoke to avoid label clash
    rticklabelsize = 12,
    rticklabelcolor = INK_SOFT,
    spinecolor = INK_SOFT,
    rgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    thetagridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

# Fill under the highest-variance series gives the chart a focal point
band!(ax, theta_closed, zeros(length(theta_closed)), series_closed[1];
    color = (IMPRINT_PALETTE[1], 0.20))

for (i, r) in enumerate(series_closed)
    lines!(ax, theta_closed, r; color = IMPRINT_PALETTE[i], linewidth = 3.5)
end

# Markers at each of the 12 monthly measurements, not just the interpolated line
for (i, r) in enumerate(series)
    scatter!(ax, theta, r; color = IMPRINT_PALETTE[i], markersize = 9, strokewidth = 0)
end

# Callout on Tropical's wet-season peak — the clearest story in the data
text!(
    ax, peak_theta, peak_r;
    text = "peak wet season",
    color = INK,
    fontsize = 16,
    font = :bold,
    align = (:center, :bottom),
    offset = (0, 14),
)

# A slim row below the plot (not a side column) keeps the circle horizontally
# centered in the square canvas
Legend(
    fig[2, 1],
    [LineElement(color = IMPRINT_PALETTE[i], linewidth = 3.5) for i in eachindex(ZONES)],
    ZONES;
    orientation = :horizontal,
    tellwidth = false,
    labelsize = 16,
    labelcolor = INK,
    backgroundcolor = ELEVATED_BG,
    framevisible = false,
)
colsize!(fig.layout, 1, Fixed(1200))
rowsize!(fig.layout, 2, Fixed(70))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
