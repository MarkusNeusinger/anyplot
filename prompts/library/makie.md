# Makie.jl

Makie.jl is the high-performance visualization ecosystem for Julia. This is
anyplot's first Julia-language entry; the file extension is **`.jl`** and the
runtime is **`julia --project=.`**, not Python and not Rscript.

**API level:** Makie 0.24. `Manifest.toml` pins this release series, and Makie
changes its API between 0.x releases; write against this one.

anyplot uses the **CairoMakie** backend exclusively — pure-Cairo, headless,
PNG/SVG/PDF out of the box, no GPU or display server required. `GLMakie` and
`WGLMakie` are interactive backends that are explicitly out of scope.

## IMPORTANT: No Workarounds

**If Makie cannot implement a plot type natively, DO NOT shell out to
matplotlib, Python, R, or another backend.**

Makie is a complete visualization grammar. Where it has no recipe for a plot,
compute the shapes in the script and draw them with `poly!`, `lines!`,
`linesegments!`, `scatter!` or `mesh!` (`plot-generator.md` → "A missing chart
type is no reason to stop"), never with another library.

Out of native CairoMakie scope:
- True interactivity (hover, zoom, brush, animation) — needs `GLMakie` /
  `WGLMakie`
- WebGL-only effects
- Ready-made network layouts — `NetworkLayout.jl` is **not** installed in the
  CI runtime, so do not `using NetworkLayout`. Compute the node positions in
  the script (a short force simulation, a circle, layers) and draw the graph
  with `linesegments!` and `scatter!`.

## Interactive Spec Handling

CairoMakie produces **static PNG only**. Same model as matplotlib / seaborn /
plotnine / ggplot2. When implementing specs that mention interactive
features:

- Specs whose PRIMARY value is interactivity (hover, zoom, click, brush) →
  **NOT_FEASIBLE**
- Specs with animation → use small multiples (facetted `Axis` grid) as a
  static alternative
- Mixed specs (static + interactive) → implement static features only, omit
  interactive silently
- **NEVER** simulate tooltips, hover states, or controls. See AR-08 in
  `prompts/quality-criteria.md`.

---

## Imports

```julia
using CairoMakie
using Makie
using DataFrames
using Colors
using ColorSchemes
using Random
using Statistics
```

Optional dataset packages available in the CI runtime: `RDatasets` (gives
`iris`, `mtcars`, `diamonds` cross-language-compatibly), `PalmerPenguins`.
`CSV` is available for ad-hoc data loading but anyplot implementations
should generate data in-memory.

Nothing outside `Project.toml` and the Julia standard library is installed.
In particular, no QR-code encoder is available: `QRCoders` and `QRCode` cap
ImageCore at 0.9 and cannot coexist with Makie 0.24.

## Reproducibility

```julia
Random.seed!(42)  # first line of the # Data block
```

## Data block

The file follows the six zones of `prompts/adaptable-code.md` in Julia syntax: the column constants above the block, one `# Data` block that builds a `DataFrame` keyed by them and ends in `df`, and plot code below `# Plot` that reads columns with `df[!, QUARTER]`:

```julia
# Columns: set these to your table's column names
const QUARTER = "Quarter"               # role: category
const PRODUCT_LINE = "Product line"     # role: group
const SALES = "Sales (thousand USD)"    # role: value

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
df = DataFrame(
    QUARTER => repeat(["Q1", "Q2", "Q3", "Q4"], 3),
    PRODUCT_LINE => repeat(["Electronics", "Clothing", "Home & Garden"]; inner = 4),
    SALES => [245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165],
)

# Plot: reads only df and the constants above
quarters = unique(df[!, QUARTER])
lines = unique(df[!, PRODUCT_LINE])
x = [findfirst(==(q), quarters) for q in df[!, QUARTER]]
group = [findfirst(==(l), lines) for l in df[!, PRODUCT_LINE]]
ax = Axis(fig[1, 1]; xlabel = QUARTER, ylabel = SALES, xticks = (1:length(quarters), quarters))
barplot!(ax, x, df[!, SALES]; dodge = group, color = IMPRINT_PALETTE[group])
Legend(fig[1, 2], [PolyElement(color = IMPRINT_PALETTE[i]) for i in eachindex(lines)], lines, PRODUCT_LINE)
```

- `QUARTER => ...` names a column by the constant's value, so the column name is typed once; `df[!, QUARTER]` reads it back, spaces and units included.
- Categories, groups and their order come from `unique(...)` over the data, never from a typed list, and each group takes its palette position. Set the axis labels from the constants.
- Limits come from the data (`ylims!(ax, 0, maximum(skipmissing(df[!, SALES])) * 1.15)`) or stay automatic, never typed numbers. The `0` there is the baseline of a bar or area chart, where the length of the mark is the value; a line or point axis takes both limits from the data, a little outside its smallest and largest value, or stays automatic. `skipmissing` keeps a missing value from a user's CSV out of the reduction instead of turning it into an error.
- A user's table can hold a missing cell: a column with one reaches the plot as `Union{Missing, Float64}`, and `boxplot!`, `violin!`, `hexbin!` and `band!` stop with an error on it. A mark that counts or summarises its values (`boxplot!`, `violin!`, `hexbin!`, `hist!`, `density!`) takes the rows that have them, `rows = dropmissing(df, [DEPARTMENT, SALARY])`, and reads `rows[!, SALARY]`; a connected mark (`lines!`, `band!`, `scatterlines!`) draws `coalesce.(df[!, SALES], NaN)`, which Makie shows as a gap. On the sample, which has no missing cell, both leave the picture unchanged.
- The palette has eight colours. A group that is the spec's colour role takes `IMPRINT_PALETTE[i]` and fails loudly at a ninth group, as the style guide's "9+: out of palette" asks. A column that colours the marks without being the colour role (each box of a box plot in its own colour) repeats the palette instead, `IMPRINT_PALETTE[mod1.(group, length(IMPRINT_PALETTE))]`, so a table with more categories than colours still draws.

## Canvas — hard rule, no deviation

The saved PNG must be **exactly** one of these two sizes (post-render gate
in `impl-review.yml` rejects anything off by more than 16 px and re-triggers
repair):

| Orientation | `Figure(size=...)` × `save(..., px_per_unit=...)` | Final PNG     |
|-------------|----------------------------------------------------|---------------|
| Landscape   | `size = (1600, 900)`, `px_per_unit = 2`            | 3200 × 1800   |
| Square      | `size = (1200, 1200)`, `px_per_unit = 2`           | 2400 × 2400   |

Pick the orientation that suits the spec. CairoMakie honours `size` and
`px_per_unit` exactly — no padding or cropping, so the saved PNG lands
on target without extra tricks. Do **not** deviate from these pairs.
Use `size`, never the old `resolution` keyword: it is deprecated and prints
a warning on every run.

## Figure Size & Sizing for 3200×1800 px (starting values — review loop tunes)

Makie's text sizes are scaled by `px_per_unit`. With `px_per_unit = 2` and
the landscape canvas, the values below produce a comfortable proportional
result; tune up or down if review feedback says so.

```julia
fig = Figure(
    size     = (1600, 900),
    fontsize = 14,          # base font; px_per_unit doubles this on save
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title       = "scatter-basic · julia · makie · anyplot.ai",
    titlesize   = 20,
    xlabel      = "X",
    ylabel      = "Y",
    xlabelsize  = 14,
    ylabelsize  = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    backgroundcolor = PAGE_BG,
)
```

Geom-equivalent sizing (Makie plot primitives):
- `scatter!(ax, x, y; markersize = 12)` — sparse data; bump down for dense.
- `lines!(ax, x, y; linewidth = 2.5)` — sparse; ~1.5 for dense overlays.

## Save (PNG, both themes)

```julia
save("plot-$(THEME).png", fig; px_per_unit = 2)
```

`px_per_unit = 2` doubles the resolution at write time — combined with the
canonical `size` values above, this is what produces 3200×1800 or
2400×2400 pixels.

## Colors

Use the Imprint palette (see `prompts/default-style-guide.md`
"Categorical Palette"). First series is **always** `#009E73`.

```julia
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — first categorical series (anyplot brand green)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (semantic anchor for bad / loss / error)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning / caution (outside the categorical pool)

# Single-series
scatter!(ax, x, y; color = IMPRINT_PALETTE[1])

# Multi-series — categorical
scatter!(ax, x, y; color = group, colormap = IMPRINT_PALETTE)

# Continuous — only the two Imprint ramps are allowed: colors and their stop
# positions, low → high, with their own stops per theme (style guide,
# "Continuous Data"). FIELDS: colored cells that fill the plot (heatmap,
# contourf, surface, map polygons). MARKS: colored points, lines, outlines or
# bars on the page. Keep only the ramps the plot uses.
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])
# Diverging: the midpoint is the page for fields and a grey that keeps 3:1 for marks
const ANYPLOT_DIV_FIELDS = cgrad([colorant"#AE3030", THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17", colorant"#4467A3"])
const ANYPLOT_DIV_MARKS = cgrad([colorant"#AE3030", THEME == "light" ? colorant"#6B6A63" : colorant"#686762", colorant"#4467A3"])
# Sequential heatmap:  heatmap!(ax, z; colormap = ANYPLOT_SEQ_FIELDS)
# Colored scatter:     scatter!(ax, x, y; color = v, colormap = ANYPLOT_SEQ_MARKS)
# Diverging heatmap:   heatmap!(ax, z; colormap = ANYPLOT_DIV_FIELDS, colorrange = (-m, m))
```

Never use `:viridis`, `:cividis`, `:BrBG`, `:Reds`/`:Blues`/`:Greens`,
`:rainbow`, `:jet`, `:hsv`, `:gist_rainbow`, or any other named
colormap — only the two Imprint ramps above are allowed.

## Theme-adaptive Chrome (Makie mapping)

Read `ANYPLOT_THEME` from the environment and flip chrome tokens. Categorical
colors stay identical between themes — only the surrounding chrome changes, and
the continuous ramps take their theme's stops.

```julia
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    backgroundcolor   = PAGE_BG,
    titlecolor        = INK,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)
```

## Plot Primitives (most common)

```julia
scatter!(ax, x, y)              # scatter
lines!(ax, x, y)                # line
barplot!(ax, x, y)              # bar from precomputed values
hist!(ax, x; bins = 30)         # histogram
density!(ax, x)                 # density
heatmap!(ax, z)                 # heatmap
contour!(ax, x, y, z)           # contour
boxplot!(ax, group, value)      # boxplot
violin!(ax, group, value)       # violin

# Small multiples: layout into a grid
ax1 = Axis(fig[1, 1]); ax2 = Axis(fig[1, 2])
```

## Script Skeleton

A complete Makie implementation reads `ANYPLOT_THEME`, generates data,
builds the figure, and saves both themed PNGs by being invoked twice with
different env values. The same single `.jl` file handles both themes — no
two-file split. It follows the zones of "Data block" above.

```julia
using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const STUDY_HOURS = "Study hours per day"  # role: x
const EXAM_SCORE = "Exam score (%)"        # role: y

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
Random.seed!(42)
hours = 6 .+ 2 .* randn(100)
df = DataFrame(STUDY_HOURS => hours, EXAM_SCORE => hours .* 8 .+ 5 .* randn(100) .+ 30)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "scatter-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = STUDY_HOURS,
    ylabel             = EXAM_SCORE,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

scatter!(ax, df[!, STUDY_HOURS], df[!, EXAM_SCORE]; color = IMPRINT_PALETTE[1], markersize = 12, strokewidth = 0)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
```

## Output Files

- Implementation: `plots/{spec-id}/implementations/julia/makie.jl` —
  executed twice with different `ANYPLOT_THEME`.
- Generated artifacts: `plot-light.png` + `plot-dark.png` (CairoMakie is
  PNG-only in this catalog; no HTML variant — GLMakie / WGLMakie are out
  of scope).

## Header Style

Julia has no docstring syntax in the Python sense. anyplot uses a `#`
comment block at the top of every `.jl` file, mirroring the conventions
for Python (triple-quoted docstring) and R (`#'` roxygen block).

```julia
# anyplot.ai
# scatter-basic: Basic Scatter Plot
# Library: Makie.jl | Julia
# Quality: pending | Created: 2026-05-22
```

The pipeline's `impl-review.yml` header-rewrite step replaces the leading
block with the canonical four-line header once a quality score is
assigned. If the file has no leading `#` block, the rewrite prepends one.

## Julia / Makie-Specific Gotchas

- `using CairoMakie` is enough — do **not** also `import Plots`. Plots.jl
  is the alternative ecosystem and is out of scope for this entry.
- Never call `display(fig)` instead of `save(...)` — `display` opens an
  interactive backend, which CI does not have.
- `@show` and bare expressions at the script level pollute stdout in
  the runner; keep the script silent except for the `save` call.
- `colorant"#RRGGBB"` (from `Colors`) is the canonical hex-to-color
  helper. Prefer it over manual `RGB(r/255, g/255, b/255)` constructors.
- For multi-series categorical color, index the palette by group position
  (`IMPRINT_PALETTE[group]`, as in "Data block") or pass
  `IMPRINT_PALETTE[1:n]` with `n = length(unique(df[!, GROUP]))` to
  `colormap = ...`, rather than letting Makie's default cycle pick the first
  color (which is **not** anyplot brand green). Count `n` from the data, never
  type it.
- The implementation file must end with a trailing newline — Julia
  parses fine without it, but the impl-review header rewrite assumes
  one.

## Makie 0.24 API Notes

The runtime is Makie 0.24 with CairoMakie 0.15. Older examples on the web
use APIs that now warn or fail:

- **Arrows:** use `arrows2d!(ax, x, y, u, v; shaftwidth = 2, tipwidth = 12,
  tiplength = 12, color = ...)`. `arrows!` is deprecated, and its
  `arrowsize`, `arrowcolor`, `linecolor` and `linewidth` attributes are now
  `tipwidth`/`tiplength`, `tipcolor`, `shaftcolor` and `shaftwidth`.
  Arrows no longer take `linestyle`.
- **Text labels:** `annotations!` is removed; use `text!`. For a label with a
  connector line to a data point, use the `annotation!` recipe.
- **Text alignment:** `align` is a tuple such as `(:left, :center)`. A bare
  symbol like `align = :center` raises an error.
- **3D shading:** pass `shading = false` to `surface!`/`mesh!`; the
  `NoShading` algorithm objects are deprecated.
- **Log-like ticks:** `LogTicks` works only with `log10`-type scales. For
  `pseudolog10` and `Symlog10` use `PseudologTicks` and `SymlogTicks`.
- **`series!`:** pass one color per series. If `color` has fewer entries
  than series, Makie cycles them and prints a warning.
- **Layout gaps:** build the grid top-down from `fig[1, 1]`. A header
  `Label` goes in row 1 and the axes start in row 2, never in row 0 or a
  negative row. `rowgap!`/`colgap!` count gaps in the layout's own
  numbering, so after a `fig[0, …]` header `rowgap!(fig.layout, 1, px)`
  resizes the wrong gap or raises "invalid row gap".
- **Polar heatmaps:** never call `heatmap!` on a `PolarAxis`. CairoMakie
  0.15 then renders the whole figure blank and raises no error. Draw each
  cell as a `band!` wedge (angles along the arc, inner and outer radius),
  map the value to a color yourself, and give the `Colorbar` an explicit
  `colormap` and `limits`.
- **Determinism:** never derive colors or ordering from `hash(...)` or from
  `Dict`/`Set` iteration order. Both change between Julia versions, so the
  same seed renders a different plot after a runtime upgrade.
