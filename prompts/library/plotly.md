# plotly

**API level:** Plotly 7. `uv.lock` pins this major; write against its API.

## Import

```python
import plotly.graph_objects as go
# or
import plotly.express as px
```

## Create Figure

```python
# Graph Objects
fig = go.Figure()
fig.add_trace(go.Scatter(x=df[DATE], y=df[PRICE]))

# Express (for quick plots)
fig = px.scatter(df, x=STUDY_HOURS, y=EXAM_SCORE)
```

## Data block

The file follows the six zones of `prompts/adaptable-code.md`. plotly express reads the tidy `df` directly with the column constants and titles the axes and the legend from the column names:

```python
# Plot: reads only df and the constants above
fig = px.bar(df, x=QUARTER, y=SALES, color=PRODUCT_LINE, barmode="group",
             color_discrete_sequence=IMPRINT_PALETTE)
```

With graph objects, loop over the groups of `df` in their own order and set the titles from the constants:

```python
fig = go.Figure()
for i, (line, rows) in enumerate(df.groupby(PRODUCT_LINE, sort=False)):
    fig.add_trace(go.Bar(x=rows[QUARTER], y=rows[SALES], name=str(line), marker_color=IMPRINT_PALETTE[i]))
fig.update_layout(xaxis_title=QUARTER, yaxis_title=SALES, legend_title_text=PRODUCT_LINE)
```

Axis ranges come from the data (`yaxis_range=[0, df[SALES].max() * 1.15]`) or stay automatic, never typed numbers. The `0` there is the baseline of a bar or area chart, where the length of the mark is the value; a line or point axis takes both limits from the data, a little outside its smallest and largest value, or stays automatic.

## Canvas — hard rule, no deviation

The saved PNG must be **exactly** one of these two sizes (post-render gate in `impl-review.yml` rejects anything off by more than 16 px and re-triggers repair):

| Orientation | write_image kwargs                         | Final PNG     |
|-------------|--------------------------------------------|---------------|
| Landscape   | `width=800, height=450, scale=4`           | 3200 × 1800   |
| Square      | `width=600, height=600, scale=4`           | 2400 × 2400   |

`fig.update_layout(autosize=True)` is **forbidden** — it overrides `width`/`height` and produces variable output. Always pass `autosize=False` together with explicit `width`, `height`. Pin the layout margins explicitly so titles/legends don't push the inner plot off-center and the long mandated title never gets clipped:

```python
fig.update_layout(
    autosize=False,
    margin=dict(l=80, r=40, t=60, b=60),   # explicit margins, never removed; t only as tall as the title needs
)
```

The top margin holds the title and nothing else: raise `t` only for a title that wraps to two lines.

Pick landscape or square based on the spec's content — same decision rule as every other library in the catalog.

## Layout & Sizing for 3200×1800 px (starting values — review-loop tunes)

```python
fig.update_layout(
    autosize=False,
    margin=dict(l=80, r=40, t=60, b=60),
    # Title kept compact — the long mandated "{spec-id} · python · plotly · anyplot.ai"
    # title would overflow at 22+px on this canvas.
    title=dict(text=title, font=dict(size=16)),
    xaxis=dict(title=dict(text=x_label, font=dict(size=12)), tickfont=dict(size=10)),
    yaxis=dict(title=dict(text=y_label, font=dict(size=12)), tickfont=dict(size=10)),
    template='plotly_white',
)

# Marker/line sizes (density-aware — see default-style-guide.md)
fig.update_traces(marker=dict(size=10))
fig.update_traces(line=dict(width=2.5))
```

See `prompts/default-style-guide.md` "Proportional Sizing" for review criteria.

## Save (PNG)

```python
# Hard target: 3200 × 1800 (landscape) or 2400 × 2400 (square). See "Canvas" above.
fig.write_image(f'plot-{THEME}.png', width=800, height=450, scale=4)         # landscape
# fig.write_image(f'plot-{THEME}.png', width=600, height=600, scale=4)       # square
```

**Note**: Requires `kaleido` for PNG export.

## Interactivity

Plotly is interactive by default (hover, zoom, pan). Write a `hovertemplate` with the units and a number format (`%{y:.1f} kg<extra></extra>`; without the empty `<extra>` a second box repeats the trace's name, `trace 0` when it has none), and set `hoverinfo="skip"` only on helper traces.
For static outputs → `write_image()`.

## Colors

Use the Imprint palette (see `prompts/default-style-guide.md` "Categorical Palette"). First series is **always** `#009E73`.

```python
IMPRINT_PALETTE = ['#009E73', '#C475FD', '#4467A3', '#BD8233',
                   '#AE3030', '#2ABCCD', '#954477', '#99B314']
ANYPLOT_AMBER = '#DDCC77'  # warning / caution (outside the categorical pool)

# Single-series
fig = go.Figure(go.Scatter(x=df[STUDY_HOURS], y=df[EXAM_SCORE], mode='markers',
                           marker=dict(color=IMPRINT_PALETTE[0])))

# Multi-series via color_discrete_sequence (plotly express): the full list, never a slice
fig = px.scatter(df, x=STUDY_HOURS, y=EXAM_SCORE, color=SCHOOL,
                 color_discrete_sequence=IMPRINT_PALETTE)

# Continuous — only the two Imprint ramps are allowed, as [position, hex] stops, low → high,
# with their own stops per theme (style guide, "Continuous Data"). FIELDS: colored cells that
# fill the plot (heatmaps, filled contours, choropleths, tiles). MARKS: colored points, lines
# (contour lines too), outlines or bars on the page. Keep only the ramps the plot uses.
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)
# Diverging: the midpoint is the page for fields and a grey that keeps 3:1 for marks
DIV_FIELDS = [[0.0, "#AE3030"], [0.5, "#FAF8F1" if THEME == "light" else "#1A1A17"], [1.0, "#4467A3"]]
DIV_MARKS = [[0.0, "#AE3030"], [0.5, "#6B6A63" if THEME == "light" else "#686762"], [1.0, "#4467A3"]]
# Sequential: color_continuous_scale=SEQ_FIELDS (or colorscale=SEQ_MARKS on markers)
# Diverging:  color_continuous_scale=DIV_FIELDS, with color_continuous_midpoint=0 (or cmid=0)
# Forbidden: any other scale ('viridis'/'cividis'/'BrBG'/'Reds'/'Blues'/'Greens'/'jet'/'hsv'/'rainbow').
```

## Theme-adaptive Chrome (plotly mapping)

```python
import os
THEME       = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG     = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK         = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT    = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID        = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

fig.update_layout(
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(
        title=dict(font=dict(color=INK)),
        tickfont=dict(color=INK_SOFT),
        gridcolor=GRID, linecolor=INK_SOFT, zerolinecolor=INK_SOFT,
    ),
    yaxis=dict(
        title=dict(font=dict(color=INK)),
        tickfont=dict(color=INK_SOFT),
        gridcolor=GRID, linecolor=INK_SOFT, zerolinecolor=INK_SOFT,
    ),
    legend=dict(
        bgcolor=ELEVATED_BG, bordercolor=INK_SOFT, borderwidth=1,
        font=dict(color=INK_SOFT),
    ),
)

fig.write_image(f'plot-{THEME}.png', width=800, height=450, scale=4)
fig.write_html(f'plot-{THEME}.html', include_plotlyjs='cdn')
```

## Output Files

- Implementation: `plots/{spec-id}/implementations/plotly.py` — executed twice with different `ANYPLOT_THEME`.
- Generated artifacts: `plot-light.png` + `plot-dark.png` + `plot-light.html` + `plot-dark.html`.

