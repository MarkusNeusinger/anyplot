# anyplot.ai
# genome-track-multi: Genome Track Viewer
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-03

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens — Imprint palette, theme-adaptive chrome
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (semantic: variants/mutations)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Constants
const PLUS_STRAND = "+"
# Display names of the spec's track values
const TRACK_NAMES = Dict(
    "genes" => "Genes", "coverage" => "Read Depth", "variants" => "Variants", "regulatory" => "Regulatory",
)
# Semantic colours per regulatory element type, palette fallback for any other type
const REG_COLORS = Dict(
    "Promoter" => IMPRINT_PALETTE[1], "Enhancer" => IMPRINT_PALETTE[3], "CTCF" => IMPRINT_PALETTE[4],
)
const CHEVRON_STEP = 1000      # bp between strand chevrons on a gene
const QUALITY_CAPTION = "Quality score"

# Columns: set these to your table's column names
const CHROM   = "chromosome"    # role: chromosome
const START   = "start"         # role: start
const STOP    = "end"           # role: end
const TRACK   = "track"         # role: track
const FEATURE = "feature_type"  # role: feature_type
const VALUE   = "value"         # role: value
const STRAND  = "strand"        # role: strand
const LABEL   = "label"         # role: label

# Data: replace this block with your own table, for example df = CSV.read("locus.csv", DataFrame)
Random.seed!(42)
chrom = "chr7"  # fictional two-gene locus, invented coordinates

# Genes: two genes on opposite strands, exon coordinates
gene_names   = ["FBXO52", "TMEM418"]
gene_strands = ["+", "-"]
exon_starts  = [[1500, 2900, 4300, 5900, 7200], [8300, 9100, 9800, 10300]]
exon_ends    = [[2100, 3500, 5000, 6700, 8000], [8800, 9500, 10050, 10700]]
exon_boost   = [48.0, 36.0]  # extra read depth over each gene's exons
exon_sd      = [9.0, 7.0]

# Coverage: read depth with peaks over the exons
cov_pos   = collect(range(1_000.0, 11_000.0, length = 400))
cov_depth = fill(8.0, 400)
for (starts, ends, boost, sd) in zip(exon_starts, exon_ends, exon_boost, exon_sd)
    for (es, ee) in zip(starts, ends)
        mask = (cov_pos .>= es) .& (cov_pos .<= ee)
        cov_depth[mask] .+= boost .+ randn(sum(mask)) .* sd
    end
end
cov_depth .= max.(0.0, cov_depth .+ randn(400) .* 2.0)

# Variants: SNP positions with quality scores
snp_pos = sort(rand(1_000:11_000, 13))
snp_q   = rand(28:99, 13)

# Regulatory elements: (start, end, type)
reg_els = [
    (1000, 1600, "Promoter"),
    (4700, 5300, "Enhancer"),
    (7100, 7600, "CTCF"),
    (9600, 10100, "Enhancer"),
]

n_exon = sum(length, exon_starts)
n_cov  = length(cov_pos)
n_snp  = length(snp_pos)
n_reg  = length(reg_els)
df = DataFrame(
    CHROM   => fill(chrom, n_exon + n_cov + n_snp + n_reg),
    START   => Float64.(vcat(reduce(vcat, exon_starts), cov_pos, snp_pos, [e[1] for e in reg_els])),
    STOP    => Float64.(vcat(reduce(vcat, exon_ends), cov_pos, snp_pos, [e[2] for e in reg_els])),
    TRACK   => vcat(fill("genes", n_exon), fill("coverage", n_cov), fill("variants", n_snp), fill("regulatory", n_reg)),
    FEATURE => vcat(fill("exon", n_exon), fill("depth", n_cov), fill("SNP", n_snp), [e[3] for e in reg_els]),
    VALUE   => vcat(fill(missing, n_exon), cov_depth, snp_q, fill(missing, n_reg)),
    STRAND  => vcat(reduce(vcat, [fill(s, length(x)) for (s, x) in zip(gene_strands, exon_starts)]),
                    fill(".", n_cov + n_snp + n_reg)),
    LABEL   => vcat(reduce(vcat, [fill(g, length(x)) for (g, x) in zip(gene_names, exon_starts)]),
                    fill("", n_cov + n_snp + n_reg)),
)

# Plot: reads only df and the constants above
# Tracks stack in the order they first appear in df: gene, coverage, variant, regulatory
tracks = unique(df[!, TRACK])
track_rows(i) = i <= length(tracks) ? dropmissing(df[isequal.(df[!, TRACK], tracks[i]), :], [START, STOP]) : df[1:0, :]
track_name(i) = i <= length(tracks) ? get(TRACK_NAMES, tracks[i], uppercasefirst(tracks[i])) : ""
genes = track_rows(1)
cov   = sort(track_rows(2), START)
vars  = track_rows(3)
regs  = track_rows(4)

reg_start = minimum(skipmissing(df[!, START]))
reg_end   = maximum(skipmissing(df[!, STOP]))
gene_list = unique(genes[!, LABEL])
gene_y    = [0.55 - (i - 1) for i in eachindex(gene_list)]

# Title: descriptive prefix + mandated suffix, size shrinks for long titles
title_str = "$(join(gene_list, "–")) Locus · genome-track-multi · julia · makie · anyplot.ai"
titlesize = max(14, round(Int, 20 * min(1.0, 67.0 / length(title_str))))

grid_col = RGBAf(INK.r, INK.g, INK.b, 0.12)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1];
    text      = title_str,
    fontsize  = titlesize,
    color     = INK,
    font      = :bold,
    tellwidth = false,
    padding   = (0, 0, 4, 2),
)

# ---- Track 1: Gene annotations ----------------------------------------
ax_gene = Axis(
    fig[2, 1];
    ylabel             = track_name(1),
    ylabelsize         = 14,
    ylabelcolor        = INK,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    bottomspinevisible = false,
    leftspinecolor     = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    yticklabelsvisible = false,
    yticksvisible      = false,
    limits             = (reg_start, reg_end, minimum(gene_y; init = 0.55) - 0.85, maximum(gene_y; init = 0.55) + 0.85),
)
hidexdecorations!(ax_gene; ticks = false, grid = false)

for (g, y) in zip(gene_list, gene_y)
    ex     = genes[genes[!, LABEL] .== g, :]
    g_from = minimum(ex[!, START])
    g_to   = maximum(ex[!, STOP])
    plus   = first(ex[!, STRAND]) == PLUS_STRAND
    side   = plus ? 1 : -1

    # Intron backbone, exon rectangles, strand chevrons, gene name with strand
    lines!(ax_gene, [g_from, g_to], [y, y]; color = INK_SOFT, linewidth = 1.5)
    for (s, e) in zip(ex[!, START], ex[!, STOP])
        poly!(ax_gene, [Point2f(s, y - 0.22), Point2f(e, y - 0.22), Point2f(e, y + 0.22), Point2f(s, y + 0.22)];
            color = IMPRINT_PALETTE[1], strokewidth = 0)
    end
    chevrons = plus ? ((g_from + CHEVRON_STEP / 2):CHEVRON_STEP:g_to) : ((g_to - 400):-CHEVRON_STEP:g_from)
    scatter!(ax_gene, collect(Float64, chevrons), fill(y + side * 0.46, length(chevrons));
        marker = plus ? :rtriangle : :ltriangle, color = INK_MUTED, markersize = 11, strokewidth = 0)
    text!(ax_gene, plus ? g_from : g_to, y + side * (plus ? 0.72 : 0.73);
        text = "$g  ($(plus ? "+" : "−"))", fontsize = 13, color = INK,
        align = (plus ? :left : :right, :center), font = :bold)
end

# ---- Track 2: Read coverage -------------------------------------------
depth = coalesce.(cov[!, VALUE], NaN)
ax_cov = Axis(
    fig[3, 1];
    ylabel             = track_name(2),
    ylabelsize         = 14,
    ylabelcolor        = INK,
    yticklabelcolor    = INK_SOFT,
    yticklabelsize     = 12,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = ELEVATED_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    bottomspinevisible = false,
    leftspinecolor     = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = grid_col,
    yticks             = 0:25:(25 * floor(Int, maximum(filter(!isnan, depth); init = 0.0) / 25 - 0.5)),
    limits             = (reg_start, reg_end, 0.0, nothing),
)
hidexdecorations!(ax_cov; ticks = false, grid = false)

band!(ax_cov, cov[!, START], zeros(length(depth)), depth;
    color = RGBAf(IMPRINT_PALETTE[3].r, IMPRINT_PALETTE[3].g, IMPRINT_PALETTE[3].b, 0.30))
lines!(ax_cov, cov[!, START], depth; color = IMPRINT_PALETTE[3], linewidth = 1.5)

# ---- Track 3: Variants (lollipops, height = quality) -------------------
ax_var = Axis(
    fig[4, 1];
    ylabel             = track_name(3),
    ylabelsize         = 14,
    ylabelcolor        = INK,
    yticklabelcolor    = INK_SOFT,
    yticklabelsize     = 12,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    bottomspinevisible = false,
    leftspinecolor     = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    limits             = (reg_start, reg_end, 0.0, 115.0),  # quality is a 0–100 scale
    yticks             = [0, 50, 100],
)
hidexdecorations!(ax_var; ticks = false, grid = false)

stem!(ax_var, vars[!, START], coalesce.(vars[!, VALUE], NaN);
    stemcolor = INK_SOFT, stemwidth = 1.2, trunkwidth = 0, color = IMPRINT_PALETTE[5], markersize = 9)

text!(ax_var, 0.012, 0.96; space = :relative,
    text = QUALITY_CAPTION, fontsize = 13, color = INK_MUTED, align = (:left, :top))

# ---- Track 4: Regulatory elements -------------------------------------
ax_reg = Axis(
    fig[5, 1];
    xlabel             = "$(first(df[!, CHROM])) position (bp)",
    ylabel             = track_name(4),
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    backgroundcolor    = ELEVATED_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    limits             = (reg_start, reg_end, 0.0, 1.0),
    yticklabelsvisible = false,
    yticksvisible      = false,
)

reg_types = unique(regs[!, FEATURE])
for r in eachrow(regs)
    clr = get(REG_COLORS, r[FEATURE], IMPRINT_PALETTE[mod1(findfirst(==(r[FEATURE]), reg_types), length(IMPRINT_PALETTE))])
    poly!(ax_reg,
        [Point2f(r[START], 0.2), Point2f(r[STOP], 0.2), Point2f(r[STOP], 0.8), Point2f(r[START], 0.8)];
        color = (clr, 0.80), strokewidth = 0)
    text!(ax_reg, (r[START] + r[STOP]) / 2, 0.5;
        text = r[FEATURE], fontsize = 12, color = INK,
        align = (:center, :center), font = :bold)
end

linkxaxes!(ax_gene, ax_cov, ax_var, ax_reg)

rowsize!(fig.layout, 1, Fixed(38))
rowsize!(fig.layout, 2, Relative(0.26))
rowsize!(fig.layout, 3, Relative(0.29))
rowsize!(fig.layout, 4, Relative(0.20))
rowsize!(fig.layout, 5, Relative(0.17))
rowgap!(fig.layout, 4)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
