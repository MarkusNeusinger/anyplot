# pygal

**API level:** Pygal 3. `uv.lock` pins this major; write against its API.

## Import

```python
import pygal
from pygal.style import Style
```

## Canvas — hard rule, no deviation

The saved PNG must be **exactly** one of these two sizes (post-render gate in `impl-review.yml` rejects anything off by more than 16 px and re-triggers repair):

- **Landscape**: `width=3200, height=1800`
- **Square**: `width=2400, height=2400`

## Create Chart

```python
chart = pygal.Bar(
    width=3200,
    height=1800,
    title=title,
    x_title=x_label,
    y_title=y_label
)
```

## Chart Types

pygal draws the data, through one of these types. The list is complete for pygal 3.1; the map packages (`pygal_maps_*`) are not installed.

```python
pygal.Bar()                   # vertical bars; pygal.HorizontalBar() lying down
pygal.StackedBar()            # stacked bars; pygal.HorizontalStackedBar() lying down
pygal.Histogram()             # bars of any width: (height, start, end)
pygal.Line()                  # lines; pygal.HorizontalLine() on its side
pygal.StackedLine(fill=True)  # stacked areas; pygal.HorizontalStackedLine() on its side
pygal.XY()                    # scatter and curves: (x, y); stroke=False for points only
pygal.DateLine()              # XY with dates on x; also DateTimeLine, TimeLine, TimeDeltaLine
pygal.Pie()                   # pie; inner_radius for a donut, half_pie=True
pygal.Box()                   # box plots; box_mode="tukey" | "1.5IQR" | "stdev" | "pstdev" | "extremes"
pygal.Dot()                   # a grid of dots sized by value, one row per series
pygal.Radar()                 # radar
pygal.Funnel()                # funnel
pygal.Gauge()                 # gauge with needles; pygal.SolidGauge() one ring per series
pygal.Pyramid()               # population pyramid; pygal.VerticalPyramid() upright
pygal.Treemap()               # treemap, two levels: series, then values
```

A value can be a dict with a style of its own: `{"value": 3, "color": "#009E73", "label": "…", "formatter": f}`. With it, some charts pygal has no type for are still pygal's own drawing:

- **Heatmap, matrix, calendar grid:** `StackedBar` with one series per row, every value 1 and colored by the datum, `{"value": 1, "color": ramp_color(SEQ_FIELDS, t), "formatter": lambda _, v=v: f"{v:.2f}"}`, `print_values=True` for numbers in the cells, `Style(opacity="1")`, and `y_labels=[{"value": i + 0.5, "label": row} for i, row in enumerate(rows)]` for the row names.
- **Gantt, waterfall, floating or range bars:** a stacked bar whose first series is the offset, `{"value": start, "color": "transparent"}`.
- **Bars of unequal width:** `Histogram` with `(height, start, end)`.

## What pygal does not draw

**The data goes in through `chart.add(...)`, and pygal draws the marks that show it.** A chart the file draws around pygal gets no Library Mastery points (`prompts/quality-criteria.md` → "The drawing route"): an empty, zero or invisible series that only starts the rendering, a `Graph` subclass or a replaced `_plot` that calls `svg.node(...)`, elements written into the finished SVG (`add_xml_filter` included), or an SVG built by hand and handed to `cairosvg`. That holds for every plot, and a plot without a pygal type needs no drawing for it: a maze is line runs in an `XY`, a chessboard equal stacked bars.

A small extra is fine (a reference line, a label, a circle or a frame added to the SVG) while pygal draws the data. It earns no Library Mastery point and costs none.

Draw the chart yourself only when no type above and no form of it can carry the data (a sankey, a network, a filled contour).

## Add Data

```python
# Plot: pygal takes plain lists, built from df below the Data block
table = df.pivot_table(index=QUARTER, columns=PRODUCT_LINE, values=SALES, sort=False)
chart.x_labels = table.index.tolist()
for line in table.columns:
    chart.add(str(line), table[line].tolist())
```

## Data block

The file follows the six zones of `prompts/adaptable-code.md`: the block still ends in a tidy `df`. pygal takes plain Python lists, never a DataFrame, so build them from `df` below the block with `.tolist()`: `df[SALES].tolist()` for one series, a `pivot_table(..., sort=False)` per group as above, and `list(zip(df[STUDY_HOURS], df[EXAM_SCORE]))` for the `(x, y)` points of an XY chart. pygal never titles an axis from a column name, so pass `x_title=QUARTER, y_title=SALES` from the constants. The palette goes in whole through `Style(colors=IMPRINT_PALETTE)`; pygal hands out the first n in order.

An XY tooltip prints raw floats, for example `1.791759469: 8.735338985`. For the tooltip alone, pass `formatter=lambda p: f"{p[0]:.2f}, {p[1]:.1f}"` in `add`: on an XY chart it gets the whole point, and `print_values=True` prints the same text in the picture. `x_value_formatter` and `value_formatter` on the chart also rewrite the tick labels, so use them only with the format the axes should show.

The tooltip hangs on dots, bars and slices, never on a line or a fill. With `show_dots=False` on every series, or `js=[]` in the chart, the page answers no hover. Where the plot shows no dots, keep the picture and give the series that carries the data invisible ones: `show_dots=True` for it, and each point as `{"value": v, "node": {"r": 9, "opacity": 0}}`. The PNG stays the same, and the page shows the value.

A `None` between the points does not break a line. pygal joins the end of one piece to the start of the next, and the picture shows a connection that is not in the data. A series that holds several separate pieces, such as the links of a network, needs `allow_interruptions=True`, in `add` or on the whole chart.

`fill=True` fills a line down to the axis, so a shape with corners of its own (a cell of a surface, a region on a map) gets a stray block below it. Replace the fill once with `chart._fill = lambda values: values`, and give each shape as one `XY` series with `fill=True` whose last point repeats the first. Don't paint such a shape with thick strokes instead: its outline frays.

## Save

```python
import os
THEME = os.getenv("ANYPLOT_THEME", "light")

chart.render_to_file(f'plot-{THEME}.svg')                 # SVG (native)
chart.render_to_png(f'plot-{THEME}.png')                  # PNG (requires cairosvg)

# Interactive HTML (pygal renders interactive JS charts)
with open(f'plot-{THEME}.html', 'wb') as f:
    f.write(chart.render())
```

The page needs no HTML of its own around the chart. If you do wrap it, for example to add a legend or a color bar, give the element around the SVG `width: 100%`: pygal's SVG has a `viewBox` but no width, so inside a flex container it shrinks to nothing and the page stays blank.

## Sizing + Theme for 3200×1800 px (starting values — review-loop tunes)

pygal's `Style` object carries ALL theme tokens. Derive them from `ANYPLOT_THEME`.

```python
import os
from pygal.style import Style

THEME       = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG     = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK         = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED   = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ('#009E73', '#C475FD', '#4467A3', '#BD8233',
                   '#AE3030', '#2ABCCD', '#954477', '#99B314')
ANYPLOT_AMBER = '#DDCC77'  # warning / caution (outside the categorical pool)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,                 # primary text
    foreground_strong=INK,          # title
    foreground_subtle=INK_MUTED,    # tooltips and map outlines; not the grid (see "Grid Opacity")
    guide_stroke_color=INK_MUTED,          # grid lines: pygal's default is black, lost on the dark page
    major_guide_stroke_color=INK_MUTED,    # grid lines at the major ticks
    colors=IMPRINT_PALETTE,         # first series = brand green
    # pygal font sizes are unitless integers, rendered into the SVG at the
    # source-pixel grid (no DPI/scale multiplier). To match matplotlib 12pt
    # @ dpi=400 (= 67 source-px), set unitless values directly to the target
    # source-pixel size — see default-style-guide.md "Why the Native-pixel
    # numbers look so much bigger".
    title_font_size=66,             # kept compact for the long mandated title
    label_font_size=44,             # tick labels (pygal calls the ticks "labels")
    major_label_font_size=44,       # major tick labels: the same size, or one axis shows two sizes
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.Bar(style=custom_style)
```

See `prompts/default-style-guide.md` "Proportional Sizing" for review criteria.

pygal draws lines at 80 % and the fills of bars, areas and slices at 70 % opacity by default, so they come out lighter than the palette in the light theme and darker in the dark one. Set `stroke_opacity="1"` and `opacity="1"` in the `Style`, but keep `opacity` below 1 where filled areas or bars overlap: at 1 the front one hides the others. Points are opaque already and take `dot_opacity` instead, for example in a dense scatter.

## Gap between axis labels and axis lines

pygal sets the x tick labels so close under the plot that at `label_font_size=44` an axis line there touches the tops of the digits. The y labels end right at their axis line. Where that happens, move the labels with style rules, which work in the PNG and in the HTML:

```python
chart = pygal.XY(
    spacing=40,  # room for the moved labels: the rules move the labels only, not the axis titles
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",   # right axis: .axis.y2 and +14px
    ],
)
```

- Keep the two `file://` entries: `css` replaces pygal's own list.
- Leave the rule out for an axis with `x_label_rotation` or `y_label_rotation`, because it would replace the rotation, and for `Radar` and `Gauge`, whose labels sit around a circle.
- A horizontal chart with a secondary axis has labels on top, which `.axis.x` also moves down. Add `"inline:.axis.x2 text { transform: translate(0, -14px); }"` after it.
- Never move labels with `add_xml_filter`. The agent chat refuses a file that calls it, so a regeneration that adds the call is not merged, however good its picture is.

## Grid

```python
chart = pygal.Bar(
    show_x_guides=True,
    show_y_guides=True
)
```

## Colors

Use the Imprint palette (see `prompts/default-style-guide.md` "Categorical Palette"). First series is **always** `#009E73`. For pygal, the palette is always passed via the `Style` object — see the Sizing + Theme section above.

```python
IMPRINT_PALETTE = ('#009E73', '#C475FD', '#4467A3', '#BD8233',
                   '#AE3030', '#2ABCCD', '#954477', '#99B314')
ANYPLOT_AMBER = '#DDCC77'  # warning / caution (outside the categorical pool)

# Single-series: IMPRINT_PALETTE[0] is still the first color pygal cycles through
custom_style = Style(..., colors=IMPRINT_PALETTE)

# Continuous data: pygal doesn't have built-in cmaps. Interpolate manually along
# the Imprint ramps — never substitute viridis or any other named cmap. Each ramp
# is a list of (position, hex) stops, low → high, with its own stops per theme
# (style guide, "Continuous Data"). FIELDS: colored cells that fill the plot
# (treemap tiles, map regions). MARKS: colored points, lines or bars on the page,
# most pygal charts. Keep only the ramps the plot uses.
import math
from itertools import pairwise
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
# Diverging (around a meaningful midpoint): the midpoint is the page for fields
# and a grey that keeps 3:1 for marks
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, "#FAF8F1" if THEME == "light" else "#1A1A17"), (1.0, "#4467A3")]
DIV_MARKS = [(0.0, "#AE3030"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#4467A3")]

def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i:i + 2], 16) * (1 - share) + int(c1[i:i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )

# One color per value: ramp_color(SEQ_MARKS, (value - lo) / (hi - lo))
```

## Grid Opacity

Pygal doesn't expose a grid alpha parameter, and `foreground_subtle` does not color the grid: the guide lines take `guide_stroke_color` and `major_guide_stroke_color`, whose default is black, which almost vanishes on the dark page. Set both from `INK_MUTED` in the `Style`, as above, so the grid stays a muted tone in both themes.

## Output Files

- Implementation: `plots/{spec-id}/implementations/pygal.py` — executed twice with different `ANYPLOT_THEME`.
- Generated artifacts: `plot-light.png` + `plot-dark.png` + `plot-light.html` + `plot-dark.html` (pygal is interactive).
