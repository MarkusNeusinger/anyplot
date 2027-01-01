# anyplot.ai
# manhattan-gwas: Manhattan Plot for GWAS
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const AMBER = colorant"#DDCC77"   # semantic anchor: significant-hit highlight

# Constants
const GENOME_WIDE_P = 5e-8   # genome-wide significance
const SUGGESTIVE_P  = 1e-5   # suggestive association

# Columns: set these to your table's column names
const CHROMOSOME = "Chromosome"   # role: chromosome
const POSITION   = "Position"     # role: position
const P_VALUE    = "P-value"      # role: p_value
const SNP_ID     = "SNP ID"       # role: snp_id

# Data: replace this block with your own table, for example df = CSV.read("gwas.csv", DataFrame)
Random.seed!(42)
chrom_names = vcat(string.(1:22), "X")
chrom_lengths_mb = Float64[
    249, 243, 198, 191, 180, 171, 159, 145, 138, 134, 135, 133,
    114, 107, 102, 90, 83, 80, 59, 64, 47, 51, 156,
]
snps_per_mb = 36.0
peak_chroms = ("2", "6", "9", "17", "X")

chrom_ids = String[]
bp        = Int[]
p_values  = Float64[]
for (name, length_mb) in zip(chrom_names, chrom_lengths_mb)
    n_snps = round(Int, length_mb * snps_per_mb)
    local_pos = sort(rand(n_snps) .* length_mb)
    neglog = -log10.(rand(n_snps))  # null distribution, mostly non-significant
    if name in peak_chroms
        peak_center = length_mb * rand()
        peak_width = length_mb * 0.015
        signal = 12.0 .* exp.(-((local_pos .- peak_center) .^ 2) ./ (2 * peak_width^2))
        neglog = neglog .+ signal .* (0.5 .+ 0.5 .* rand(n_snps))
    end
    append!(chrom_ids, fill(name, n_snps))
    append!(bp, round.(Int, local_pos .* 1e6))
    append!(p_values, 10.0 .^ (-neglog))
end
df = DataFrame(
    CHROMOSOME => chrom_ids,
    POSITION => bp,
    P_VALUE => p_values,
    # simulated variants carry their place as ID; a real table shows its rs numbers here
    SNP_ID => ["chr$(c): $(round(b / 1e6; digits = 1)) Mb" for (c, b) in zip(chrom_ids, bp)],
)

# Plot: reads only df and the constants above
chroms = unique(df[!, CHROMOSOME])
group = [findfirst(==(c), chroms) for c in df[!, CHROMOSOME]]
chrom_len = [maximum(df[group .== k, POSITION]) for k in eachindex(chroms)]
offsets = cumsum(vcat(0, chrom_len[1:(end - 1)]))
x = (df[!, POSITION] .+ offsets[group]) ./ 1e6        # cumulative position in Mb
y = coalesce.(-log10.(df[!, P_VALUE]), NaN)   # a missing p-value draws as a gap
chrom_centers = (offsets .+ chrom_len ./ 2) ./ 1e6
point_colors = [isodd(k) ? IMPRINT_PALETTE[1] : IMPRINT_PALETTE[3] for k in group]

genome_wide_threshold = -log10(GENOME_WIDE_P)   # ≈ 7.30
suggestive_threshold  = -log10(SUGGESTIVE_P)    # 5.0
significant = y .> genome_wide_threshold

# Strongest variant of each chromosome that carries a genome-wide significant hit
top_idx = Int[]
for k in eachindex(chroms)
    rows = findall(group .== k)
    best = rows[argmax(replace(y[rows], NaN => -Inf))]
    y[best] > genome_wide_threshold && push!(top_idx, best)
end

title_text = "manhattan-gwas · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = CHROMOSOME,
    ylabel             = "-log10(p-value)",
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
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible  = false,
)
ax.xticks = (chrom_centers, chroms)

scatter!(
    ax, x, y;
    color = point_colors, markersize = 3, alpha = 0.6, strokewidth = 0,
)
scatter!(
    ax, x[significant], y[significant];
    color = AMBER, markersize = 8, strokewidth = 0.6, strokecolor = INK,
    label = "Genome-wide significant SNP",
)

text!(
    ax, Point2f.(x[top_idx], y[top_idx] .+ 0.35);
    text = df[top_idx, SNP_ID], color = INK_SOFT, fontsize = 11,
    align = (:center, :bottom),
)

# Headroom above the tallest labeled peak keeps the top-left legend clear of it
ylims!(ax, -0.3, maximum(filter(!isnan, y)) + 3.0)

hlines!(
    ax, [suggestive_threshold];
    color = INK_MUTED, linestyle = :dot, linewidth = 2,
    label = "Suggestive (p < 1×10⁻⁵)",
)
hlines!(
    ax, [genome_wide_threshold];
    color = AMBER, linestyle = :dash, linewidth = 2.5,
    label = "Genome-wide significance (p < 5×10⁻⁸)",
)

axislegend(
    ax; position = :lt, backgroundcolor = ELEVATED_BG, framevisible = false,
    labelcolor = INK, labelsize = 12, patchsize = (18, 4),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
