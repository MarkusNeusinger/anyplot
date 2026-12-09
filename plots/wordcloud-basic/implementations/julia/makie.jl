# anyplot.ai
# wordcloud-basic: Basic Word Cloud
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Makie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants: sentiment semantics (style guide's semantic exception); other levels take muted ink
const SENTIMENT_COLORS = Dict("Positive" => IMPRINT_PALETTE[1], "Negative" => IMPRINT_PALETTE[5])

# Columns: set these to your table's column names
const WORD = "Term"                 # role: word
const FREQUENCY = "Mentions"        # role: frequency
const SENTIMENT = "Sentiment"       # optional colour column, not a spec role

# Data: support-ticket terms for a smart-thermostat app; replace with your own table
df = DataFrame(
    WORD => [
        "app", "easy", "battery", "love", "setup", "temperature", "sync", "schedule",
        "notifications", "intuitive", "energy", "savings", "reliable", "design",
        "support", "helpful", "wifi", "remote", "control", "integration", "voice",
        "assistant", "update", "features", "price", "interface", "compatibility",
        "recommend", "sleek", "response", "connection", "slow", "laggy", "bugs",
        "confusing", "glitch", "freeze", "restart", "unresponsive", "complicated",
        "expensive", "manual", "disappointed", "refund",
    ],
    FREQUENCY => [
        340, 290, 260, 245, 230, 210, 195, 180,
        165, 155, 145, 138, 130, 122,
        115, 108, 102, 96, 90, 85, 80,
        75, 70, 66, 62, 58, 54,
        50, 47, 44, 41, 38, 35, 33,
        30, 28, 26, 24, 22, 20,
        19, 18, 17, 16,
    ],
    SENTIMENT => [
        "Neutral", "Positive", "Neutral", "Positive", "Neutral", "Neutral", "Neutral", "Neutral",
        "Neutral", "Positive", "Neutral", "Positive", "Positive", "Neutral",
        "Neutral", "Positive", "Neutral", "Neutral", "Neutral", "Neutral", "Neutral",
        "Neutral", "Neutral", "Neutral", "Neutral", "Neutral", "Neutral",
        "Positive", "Positive", "Neutral", "Neutral", "Negative", "Negative", "Negative",
        "Negative", "Negative", "Negative", "Negative", "Negative", "Negative",
        "Negative", "Neutral", "Negative", "Negative",
    ],
)

# Plot: reads only df and the constants above
has_sentiment = SENTIMENT in names(df)
rows = dropmissing(df, has_sentiment ? [WORD, FREQUENCY, SENTIMENT] : [WORD, FREQUENCY])
rows = rows[sortperm(rows[!, FREQUENCY]; rev = true), :]
words = String.(rows[!, WORD])
freq = Float64.(rows[!, FREQUENCY])

# Font size scaled by sqrt(frequency) so glyph area tracks word frequency
min_fs, max_fs = 26.0, 124.0
scaled = sqrt.(freq)
span = max(maximum(scaled) - minimum(scaled), eps())
fontsizes = min_fs .+ (scaled .- minimum(scaled)) ./ span .* (max_fs - min_fs)

# Colour encodes sentiment (style guide's semantic exception): positive -> brand
# green, negative -> matte red, anything else -> muted ink
sentiments = has_sentiment ? string.(rows[!, SENTIMENT]) : fill("Neutral", nrow(rows))
levels = unique(sentiments)
level_colors = [get(SENTIMENT_COLORS, lv, INK_MUTED) for lv in levels]
colors = [level_colors[findfirst(==(s), levels)] for s in sentiments]

fig = Figure(
    size            = (1600, 900),
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = "wordcloud-basic · julia · makie · anyplot.ai",
    titlesize       = 20,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -800, 800)
ylims!(ax, -450, 450)

# Word placement: Archimedean spiral search on real glyph metrics, no overlap
font = Makie.defaultfont()
x_bound, y_bound = 780.0, 430.0

placed = Tuple{Float64,Float64,Float64,Float64}[]  # (cx, cy, halfwidth, halfheight)

overlaps(cx, cy, hw, hh) = any(
    abs(cx - px) < hw + phw && abs(cy - py) < hh + phh
    for (px, py, phw, phh) in placed
)

for i in eachindex(words)
    wh = widths(Makie.text_bb(words[i], font, fontsizes[i]))
    pad = 0.07 * fontsizes[i] + 2.0  # gap grows with the word, so big words stay apart
    hw, hh = wh[1] / 2 + pad, wh[2] / 2 + pad

    cx, cy = 0.0, 0.0
    if !isempty(placed)
        theta, radius = 0.0, 0.0
        step = 0.28
        tries = 0
        while true
            cx = radius * cos(theta)
            cy = radius * sin(theta) * 0.6
            fits_bounds = abs(cx) + hw <= x_bound && abs(cy) + hh <= y_bound
            tries += 1
            if (fits_bounds && !overlaps(cx, cy, hw, hh)) || tries >= 20000
                break
            end
            theta += step
            radius += 1.6 * step
        end
    end

    push!(placed, (cx, cy, hw, hh))
    text!(ax, cx, cy; text = words[i], fontsize = fontsizes[i],
          color = colors[i], font = font, markerspace = :data, align = (:center, :center))
end

Legend(
    fig[2, 1],
    [PolyElement(color = c) for c in level_colors],
    string.(levels),
    SENTIMENT;
    orientation     = :horizontal,
    titleposition   = :left,
    labelsize       = 16,
    titlesize       = 16,
    labelcolor      = INK,
    titlecolor      = INK,
    framevisible    = false,
    backgroundcolor = PAGE_BG,
    tellwidth       = false,
    tellheight      = true,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
