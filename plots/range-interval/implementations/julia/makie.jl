# anyplot.ai
# range-interval: Range Interval Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const JOB_TITLE = "Job Title"                     # role: category
const MIN_SALARY = "Minimum Salary (USD thousands)"  # role: min_value
const MAX_SALARY = "Maximum Salary (USD thousands)"  # role: max_value

# Data: annual base salary ranges by job title at a mid-size tech company
# (USD thousands); replace this block with your own table, for example df = CSV.read("ranges.csv", DataFrame)
df = DataFrame(
    JOB_TITLE => [
        "Support Specialist", "QA Analyst", "Data Analyst", "Frontend Developer",
        "Backend Developer", "DevOps Engineer", "Product Manager", "Data Scientist",
        "Senior Engineer", "Engineering Manager", "Principal Engineer", "VP of Engineering",
    ],
    MIN_SALARY => [42, 48, 55, 62, 68, 75, 82, 90, 105, 120, 145, 175],
    MAX_SALARY => [58, 66, 76, 85, 94, 102, 118, 130, 150, 175, 205, 260],
)

# Plot: reads only df and the constants above
# Sorted by midpoint so the chart reads as a low-to-high career ladder.
rows = dropmissing(df, [JOB_TITLE, MIN_SALARY, MAX_SALARY])
rows = rows[sortperm(rows[!, MIN_SALARY] .+ rows[!, MAX_SALARY]), :]
job_titles = rows[!, JOB_TITLE]
min_salary = Float64.(rows[!, MIN_SALARY])
max_salary = Float64.(rows[!, MAX_SALARY])
positions = 1:length(job_titles)

spread = max_salary .- min_salary
widest_idx = argmax(spread)

# Ticks every 25 units so each bound can be read off the axis.
tick_step = 25
tick_start = floor(Int, minimum(min_salary) / tick_step) * tick_step
max_salary_tick = ceil(Int, maximum(max_salary) / tick_step) * tick_step

# --- Title (scales fontsize to length; 67 chars is the style-guide baseline) --
title_text = "Salary Ranges by Job Title · range-interval · julia · makie · anyplot.ai"
ratio = length(title_text) > 67 ? 67 / length(title_text) : 1.0
titlesize = max(round(Int, 20 * ratio), 13)

# --- Plot ---------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = titlesize,
    titlecolor         = INK,
    xlabel             = "Annual Base Salary (USD thousands)",
    ylabel             = JOB_TITLE,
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
    yticks             = (positions, job_titles),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xticks             = tick_start:tick_step:max_salary_tick,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible      = false,
    xautolimitmargin   = (0.03, 0.22),
)

# Alternating row bands (every other category) for scan-ability across 12 rows.
band_rows = collect(positions)[2:2:end]
hspan!(ax, band_rows .- 0.5, band_rows .+ 0.5; color = (INK_SOFT, 0.07))

rangebars!(
    ax, positions, min_salary, max_salary;
    direction = :x,
    color = (BRAND, 0.55),
    whiskerwidth = 0,
    linewidth = 16,
)

scatter!(ax, min_salary, positions; color = BRAND, markersize = 14, strokewidth = 1.5, strokecolor = PAGE_BG)
scatter!(ax, max_salary, positions; color = BRAND, markersize = 14, strokewidth = 1.5, strokecolor = PAGE_BG)

# Callout on the widest-range category to give readers an immediate takeaway
# beyond the sort order alone.
text!(
    ax, max_salary[widest_idx] + 0.02 * maximum(max_salary), positions[widest_idx];
    text = "Widest range: \$$(round(Int, spread[widest_idx]))K spread",
    color = INK, fontsize = 12, align = (:left, :center),
)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
