# anyplot.ai
# radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-29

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
const NAME   = "Technology"          # role: name
const RING   = "Time horizon"        # role: ring
const SECTOR = "Sector"              # role: sector
const ANGLE  = "Position in sector"  # role: x_angle

# Data: replace this block with your own table, for example df = CSV.read("radar.csv", DataFrame)
Random.seed!(42)
items = [
    ("LLM APIs", "AI & ML", "Adopt", 0.25),
    ("Vector DBs", "AI & ML", "Adopt", 0.75),
    ("RAG", "AI & ML", "Trial", 0.30),
    ("Fine-tuning", "AI & ML", "Trial", 0.72),
    ("Multimodal AI", "AI & ML", "Assess", 0.28),
    ("AI Agents", "AI & ML", "Assess", 0.68),
    ("AGI Infra", "AI & ML", "Hold", 0.50),
    ("Kubernetes", "Cloud & Infra", "Adopt", 0.25),
    ("Terraform", "Cloud & Infra", "Adopt", 0.75),
    ("eBPF", "Cloud & Infra", "Trial", 0.35),
    ("WASM", "Cloud & Infra", "Trial", 0.72),
    ("Edge Native", "Cloud & Infra", "Assess", 0.45),
    ("Unikernels", "Cloud & Infra", "Hold", 0.50),
    ("Zero Trust", "Security", "Adopt", 0.50),
    ("SBOM", "Security", "Trial", 0.28),
    ("Sigstore", "Security", "Trial", 0.72),
    ("Confidential Comp", "Security", "Assess", 0.50),
    ("Post-Quantum", "Security", "Hold", 0.42),
    ("GitHub Actions", "DevEx", "Adopt", 0.25),
    ("Dev Containers", "DevEx", "Adopt", 0.75),
    ("OpenTelemetry", "DevEx", "Trial", 0.20),
    ("AI Code Assist", "DevEx", "Trial", 0.72),
    ("Backstage", "DevEx", "Assess", 0.50),
    ("DORA Metrics", "DevEx", "Assess", 0.65),
]
df = DataFrame(
    NAME => [it[1] for it in items],
    SECTOR => [it[2] for it in items],
    RING => [it[3] for it in items],
    ANGLE => [it[4] for it in items],
)

# Plot: reads only df and the constants above
sectors = unique(df[!, SECTOR])
rings = unique(df[!, RING])
n_sec = length(sectors)
n_ring = length(rings)
sec_idx = [findfirst(==(s), sectors) for s in df[!, SECTOR]]
ring_idx = [findfirst(==(r), rings) for r in df[!, RING]]

# Three-quarter layout: the open quarter at the bottom (225° to 315°) holds the ring names
TOTAL_SPAN  = 3π / 2
SECTOR_SPAN = TOTAL_SPAN / n_sec
CHART_START = -π / 4
sector_starts = [CHART_START + i * SECTOR_SPAN for i in 0:(n_sec - 1)]
ring_bounds = 0.95 .* ((0:n_ring) ./ n_ring) .^ 0.85
ring_centers = [(ring_bounds[i] + ring_bounds[i + 1]) / 2 for i in 1:n_ring]
R_OUT = ring_bounds[end]
sector_colors = [IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for i in 1:n_sec]

pol2cart(r, θ) = (r * cos(θ), r * sin(θ))

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(fig[2, 1]; backgroundcolor = PAGE_BG, aspect = DataAspect())
hidedecorations!(ax)
hidespines!(ax)

n_arc = 120
arc_span = LinRange(CHART_START, CHART_START + TOTAL_SPAN, n_arc)

# Ring fills: alternating neutral shading separates the time horizons
for i in 1:n_ring
    outer = [Point2f(pol2cart(ring_bounds[i + 1], t)...) for t in arc_span]
    inner = i == 1 ? [Point2f(0, 0)] : [Point2f(pol2cart(ring_bounds[i], t)...) for t in reverse(arc_span)]
    poly!(ax, vcat(outer, inner); color = (INK, isodd(i) ? 0.08 : 0.02), strokewidth = 0)
end

# Sector tints
for i in 1:n_sec
    pts = vcat([Point2f(0, 0)], [Point2f(pol2cart(R_OUT, t)...) for t in LinRange(sector_starts[i], sector_starts[i] + SECTOR_SPAN, n_arc)])
    poly!(ax, pts; color = (sector_colors[i], 0.07f0), strokewidth = 0)
end

# Ring outlines, continued faintly through the open quarter so the ring names sit between them
gap_span = LinRange(CHART_START + TOTAL_SPAN, CHART_START + 2π, n_arc)
for (k, r) in enumerate(ring_bounds)
    k == 1 && continue
    lines!(ax, r .* cos.(arc_span), r .* sin.(arc_span); color = (INK, 0.30f0), linewidth = k == length(ring_bounds) ? 1.5f0 : 0.8f0)
    lines!(ax, r .* cos.(gap_span), r .* sin.(gap_span); color = (INK, 0.22f0), linewidth = 0.8f0, linestyle = :dot)
end

# Sector dividers
for θ in [sector_starts; CHART_START + TOTAL_SPAN]
    x2, y2 = pol2cart(R_OUT, θ)
    lines!(ax, [0.0, x2], [0.0, y2]; color = (INK, 0.28f0), linewidth = 1.0f0)
end

# Ring names in the open quarter, centred on each band
for i in 1:n_ring
    xl, yl = pol2cart(ring_centers[i], -π / 2)
    text!(ax, xl, yl; text = rings[i], fontsize = 15, color = INK_SOFT, align = (:center, :center))
end

# Sector headers outside the outer ring
for i in 1:n_sec
    θ_mid = sector_starts[i] + SECTOR_SPAN / 2
    xl, yl = pol2cart(R_OUT + 0.08, θ_mid)
    text!(ax, xl, yl; text = sectors[i], fontsize = 18, font = :bold, color = sector_colors[i],
          align = (cos(θ_mid) > 0.15 ? :left : (cos(θ_mid) < -0.15 ? :right : :center), sin(θ_mid) > 0.15 ? :bottom : :top))
end

# Items: marker inside its own ring and sector cell, name beside the marker
angle_frac = coalesce.(df[!, ANGLE], 0.5)
θs = [sector_starts[sec_idx[k]] + angle_frac[k] * SECTOR_SPAN for k in 1:nrow(df)]
rs = [ring_centers[ring_idx[k]] for k in 1:nrow(df)]
xs = rs .* cos.(θs)
ys = rs .* sin.(θs)
scatter!(ax, xs, ys; color = sector_colors[sec_idx], markersize = 15, strokewidth = 1.2, strokecolor = PAGE_BG)
right = cos.(θs) .>= 0
text!(ax, xs, ys; text = df[!, NAME], fontsize = 14, color = INK,
      align = [(r ? :left : :right, :center) for r in right],
      offset = [(r ? 11 : -11, 0) for r in right])

xlims!(ax, -1.3, 1.3)
ylims!(ax, -1.1, 1.15)

title_str = "radar-innovation-timeline · julia · makie · anyplot.ai"
title_fontsize = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 22
Label(fig[1, 1], title_str; fontsize = title_fontsize, color = INK, tellwidth = false)

legend_elems = [MarkerElement(color = sector_colors[i], marker = :circle, markersize = 15) for i in 1:n_sec]
Legend(fig[3, 1], legend_elems, sectors; orientation = :horizontal, framevisible = false,
       labelcolor = INK_SOFT, labelsize = 15, tellwidth = false)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
