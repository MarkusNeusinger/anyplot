# anyplot.ai
# heatmap-cohort-retention: Cohort Retention Heatmap
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-20

using CairoMakie
using Colors
using ColorSchemes
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells fill the plot), stops per theme
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const COHORT = "Signup cohort"              # role: cohort
const PERIOD = "Months since signup"        # role: period
const RETENTION = "Retention rate (%)"      # role: retention_rate
const COHORT_SIZE = "Cohort size (users)"   # role: cohort_size

# Data: replace this block with your own table, for example df = CSV.read("retention.csv", DataFrame)
# Monthly SaaS cohort retention, Jan-Dec 2024; one row per observed cohort and period
Random.seed!(42)
cohort_names = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024", "Jun 2024",
                "Jul 2024", "Aug 2024", "Sep 2024", "Oct 2024", "Nov 2024", "Dec 2024"]
cohort_sizes = [2840, 3120, 2950, 3350, 3180, 2760, 2990, 3410, 3050, 2820, 3200, 3680]
base_rates = [1.00, 0.68, 0.52, 0.42, 0.35, 0.30, 0.26, 0.23, 0.20, 0.18, 0.16, 0.15]
cohort_quality = [1.00, 0.97, 1.03, 0.98, 1.05, 0.99, 1.02, 0.96, 1.04, 1.01, 0.98, 1.03]
n_cohorts = length(cohort_names)
rows = [(c, p) for c in 1:n_cohorts for p in 0:(n_cohorts - c)]
noise = randn(length(rows))
df = DataFrame(
    COHORT => [cohort_names[c] for (c, p) in rows],
    PERIOD => [p for (c, p) in rows],
    RETENTION => [p == 0 ? 100.0 : clamp((base_rates[p + 1] * cohort_quality[c] + noise[i] * 0.015) * 100, 5.0, 99.9)
                  for (i, (c, p)) in enumerate(rows)],
    COHORT_SIZE => [cohort_sizes[c] for (c, p) in rows],
)

# Plot: reads only df and the constants above
cohorts = unique(df[!, COHORT])
periods = sort(unique(df[!, PERIOD]))
sizes = [first(skipmissing(df[df[!, COHORT] .== c, COHORT_SIZE])) for c in cohorts]
y_labels = ["$(c) ($(replace(string(s), r"(?<=\d)(?=(\d{3})+$)" => ",")))" for (c, s) in zip(cohorts, sizes)]
x_labels = ["Month $(p)" for p in periods]

# grid[period, cohort]; NaN where the period has not elapsed yet (triangular shape)
grid = fill(NaN, length(periods), length(cohorts))
for r in eachrow(df)
    grid[findfirst(==(r[PERIOD]), periods), findfirst(==(r[COHORT]), cohorts)] = coalesce(r[RETENTION], NaN)
end

# Text color with the higher WCAG contrast against the cell color
lin(c) = c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055)^2.4
lum(c) = 0.2126 * lin(red(c)) + 0.7152 * lin(green(c)) + 0.0722 * lin(blue(c))
contrast(a, b) = (max(lum(a), lum(b)) + 0.05) / (min(lum(a), lum(b)) + 0.05)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title               = "heatmap-cohort-retention · julia · makie · anyplot.ai",
    titlesize           = 20,
    titlecolor          = INK,
    xlabel              = PERIOD,
    xlabelcolor         = INK,
    xlabelsize          = 14,
    ylabel              = COHORT,
    ylabelcolor         = INK,
    ylabelsize          = 14,
    xticklabelsize      = 12,
    yticklabelsize      = 12,
    xticklabelcolor     = INK_SOFT,
    yticklabelcolor     = INK_SOFT,
    xtickcolor          = PAGE_BG,
    ytickcolor          = PAGE_BG,
    xticklabelrotation  = π / 4,
    backgroundcolor     = PAGE_BG,
    topspinevisible     = true,
    rightspinevisible   = true,
    topspinecolor       = INK_SOFT,
    rightspinecolor     = INK_SOFT,
    leftspinecolor      = INK_SOFT,
    bottomspinecolor    = INK_SOFT,
    xgridvisible        = false,
    ygridvisible        = false,
    yreversed           = true,
    xticks              = (1:length(periods), x_labels),
    yticks              = (1:length(cohorts), y_labels),
)

# NaN cells take the page color, leaving the empty triangle
hm = heatmap!(ax, 1:length(periods), 1:length(cohorts), grid;
    colormap   = ANYPLOT_SEQ_FIELDS,
    colorrange = (0.0, 100.0),
    nan_color  = PAGE_BG,
)

# In-cell percentages, one batched text! call over the observed cells
text_xs = [findfirst(==(p), periods) for p in df[!, PERIOD]]
text_ys = [findfirst(==(c), cohorts) for c in df[!, COHORT]]
cell_colors = [get(ANYPLOT_SEQ_FIELDS, coalesce(v, 0.0) / 100) for v in df[!, RETENTION]]
text_colors = [contrast(bg, colorant"#1A1A17") >= contrast(bg, colorant"#FFFFFF") ? colorant"#1A1A17" : colorant"#FFFFFF" for bg in cell_colors]
text!(ax, text_xs, text_ys;
    text     = [ismissing(v) ? "" : "$(round(Int, v))%" for v in df[!, RETENTION]],
    color    = text_colors,
    align    = (:center, :center),
    fontsize = 12,
)

Colorbar(fig[1, 2], hm;
    label          = RETENTION,
    labelcolor     = INK,
    labelsize      = 14,
    ticklabelcolor = INK_SOFT,
    ticklabelsize  = 12,
    tickcolor      = INK_SOFT,
    width          = 22,
)

colgap!(fig.layout, 8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
