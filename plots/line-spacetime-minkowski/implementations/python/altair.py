"""anyplot.ai
line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 (brand green) belongs to the moving observer alone
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LIGHT_COLOR = IMPRINT_PALETTE[3]  # light lines take ochre, a colour no worldline uses
WORLDLINE_COLORS = [IMPRINT_PALETTE[i] for i in (1, 2, 4, 5, 6, 7)]

# Constants
BETA = 0.6  # speed of the moving observer as a fraction of c, moving toward +x
GAMMA = 1 / np.sqrt(1 - BETA**2)
EPS = 1e-9
EVENT = "event"  # the spec's kind for a single point
WORLDLINE = "worldline"  # the spec's kind for one point of a moving object's path


def boost(xp, ctp):
    """Primed (x′, ct′) of the moving observer back to upright (x, ct)."""
    return GAMMA * (xp + BETA * ctp), GAMMA * (ctp + BETA * xp)


def fmt(v):
    return f"{v:.1f}".replace("-", "−")


def tick_values(lo, hi, step):
    return [float(v) for v in np.arange(np.ceil(lo / step) * step, hi, step)]


# Columns: set these to your table's column names
OBJECT = "Object"  # role: object
KIND = "Kind"  # role: kind
STEP = "Step"  # role: step
X = "Position x (light-years)"  # role: x
CT = "Time ct (light-years)"  # role: ct

# Data: replace this block with your own table, for example df = pd.read_csv("spacetime.csv")
# An interstellar cruise: the liner leaves Sol Spaceport at the origin at 0.6c for Halcyon Resort,
# 4 light-years away; two fireworks flashes are simultaneous for the passengers, not for the ports.
liner_ct = np.linspace(0, 4 / BETA, 11)
df = pd.concat(
    [
        pd.DataFrame({OBJECT: "Sol Spaceport", KIND: WORLDLINE, STEP: [1, 2], X: [0.0, 0.0], CT: [-3.0, 8.0]}),
        pd.DataFrame({OBJECT: "Halcyon Resort", KIND: WORLDLINE, STEP: [1, 2], X: [4.0, 4.0], CT: [-3.0, 8.0]}),
        pd.DataFrame(
            {OBJECT: "Aurora cruise liner", KIND: WORLDLINE, STEP: range(1, 12), X: BETA * liner_ct, CT: liner_ct}
        ),
        pd.DataFrame(
            {
                OBJECT: ["Fireworks A at Tern", "Fireworks B at Halcyon"],
                KIND: EVENT,
                STEP: 1,
                X: [-1.0, 4.0],
                CT: [1.8, 4.8],
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
# An object with several rows is a path, an object with one row an event; the kind labels are free text
is_path = df.groupby(OBJECT)[X].transform("size") > 1
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
XF, CTF = X.translate(ESCAPE), CT.translate(ESCAPE)

# Equal scales: one span for both axes, origin inside with room on every side
x_lo0, x_hi0 = min(df[X].min(), 0.0), max(df[X].max(), 0.0)
ct_lo0, ct_hi0 = min(df[CT].min(), 0.0), max(df[CT].max(), 0.0)
span = max(x_hi0 - x_lo0, ct_hi0 - ct_lo0) * 1.28
x_mid = (x_lo0 + x_hi0) / 2
x_lo, x_hi = x_mid - span / 2, x_mid + span / 2
ct_hi = ct_hi0 + 0.07 * span
ct_lo = ct_hi - span
far = 2 * span

# One round 1-2-5 step for the upright axes and, in primed units, for the tilted ones
_raw_step = span / 7
TICK_STEP = next(
    c * 10 ** np.floor(np.log10(_raw_step))
    for c in (1, 2, 5, 10)
    if c * 10 ** np.floor(np.log10(_raw_step)) >= _raw_step
)

xs = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
ys = alt.Scale(domain=[ct_lo, ct_hi], nice=False, zero=False)
x_enc = alt.X(
    XF, type="quantitative", scale=xs, title=X, axis=alt.Axis(values=tick_values(x_lo, x_hi, TICK_STEP), format="g")
)
y_enc = alt.Y(
    CTF, type="quantitative", scale=ys, title=CT, axis=alt.Axis(values=tick_values(ct_lo, ct_hi, TICK_STEP), format="g")
)
x2_enc = alt.X2("x_end")
y2_enc = alt.Y2("ct_end")

# Future and past: one neutral tint between the light lines
cone_x = np.linspace(x_lo, x_hi, 241)
cone = pd.concat(
    [
        pd.DataFrame({X: cone_x, CT: np.abs(cone_x), "ct_end": far, "region": "future"}),
        pd.DataFrame({X: cone_x, CT: -np.abs(cone_x), "ct_end": -far, "region": "past"}),
    ]
)
cone_layer = (
    alt.Chart(cone).mark_area(color=INK, opacity=0.07, clip=True).encode(x=x_enc, y=y_enc, y2=y2_enc, detail="region:N")
)

# Region labels, placed inside each region from the plot's extent
regions = pd.DataFrame(
    {
        X: [-0.42 * ct_hi, -0.32 * ct_lo, x_hi - 0.12 * span],
        CT: [0.86 * ct_hi, 0.78 * ct_lo, -0.08 * span],
        "label": ["FUTURE", "PAST", "ELSEWHERE"],
    }
)
region_layer = (
    alt.Chart(regions)
    .mark_text(fontSize=15, fontWeight="bold", color=INK_SOFT, opacity=0.75)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

# Light lines x = ct and x = −ct, through the origin to the plot edges
light = pd.DataFrame({X: [-far, far], CT: [-far, -far], "x_end": [far, -far], "ct_end": [far, far]})
light_layer = (
    alt.Chart(light)
    .mark_rule(color=LIGHT_COLOR, strokeWidth=2.2, clip=True)
    .encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)
light_tag = min(0.72 * ct_hi, -0.78 * x_lo)
light_label = pd.DataFrame({X: [-light_tag], CT: [light_tag], "label": ["light line  x = −ct"]})
light_label_layer = (
    alt.Chart(light_label)
    .mark_text(color=LIGHT_COLOR, fontSize=13, fontWeight="bold", angle=45, dy=-10)
    .encode(x=x_enc, y=y_enc, text="label:N")
)

# Upright axes x and ct through the origin, in the neutral ink
upright = pd.DataFrame({X: [-far, 0.0], CT: [0.0, -far], "x_end": [far, 0.0], "ct_end": [0.0, far]})
upright_layer = (
    alt.Chart(upright).mark_rule(color=INK, strokeWidth=1.4, clip=True).encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)

# Tilted axes of the moving observer: ct′ is x = β·ct, x′ is ct = β·x
tilted = pd.DataFrame(
    {X: [-far * BETA, -far], CT: [-far, -far * BETA], "x_end": [far * BETA, far], "ct_end": [far, far * BETA]}
)
tilted_layer = (
    alt.Chart(tilted)
    .mark_rule(color=IMPRINT_PALETTE[0], strokeWidth=2, clip=True)
    .encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)

# Axis names at the positive ends, just inside the plot
ct_name = min(ct_hi, x_hi / BETA) * 0.97
x_name = min(x_hi, ct_hi / BETA) * 0.97
name_ct = pd.DataFrame({X: [BETA * ct_name], CT: [ct_name], "label": ["ct′"]})
name_x = pd.DataFrame({X: [x_name], CT: [BETA * x_name], "label": ["x′"]})
tilted_name_layer = alt.Chart(name_ct).mark_text(
    color=IMPRINT_PALETTE[0], fontSize=19, fontWeight="bold", dx=-14
).encode(x=x_enc, y=y_enc, text="label:N") + alt.Chart(name_x).mark_text(
    color=IMPRINT_PALETTE[0], fontSize=19, fontWeight="bold", dy=-14
).encode(x=x_enc, y=y_enc, text="label:N")

# Ticks on the tilted axes: every TICK_STEP primed units like the upright axes; one primed unit
# is √((1+β²)/(1−β²)) upright units long on the page, so the tilted ticks stand wider apart
tick_step = TICK_STEP
# x of the rest worldlines (constant position): a ct′ label just left of one moves to the axis's left side
rest_x = [g[X].iloc[0] for _, g in df[is_path].groupby(OBJECT) if np.ptp(g[X]) < EPS]
ticks_rows = []
for k in range(-int(np.ceil(far / tick_step)), int(np.ceil(far / tick_step)) + 1):
    if k == 0:
        continue
    for axis_name, is_time_axis, (tx, tct) in (
        ("ct′", True, boost(0.0, k * tick_step)),
        ("x′", False, boost(k * tick_step, 0.0)),
    ):
        inside = x_lo + 0.02 * span < tx < x_hi - 0.06 * span and ct_lo + 0.02 * span < tct < ct_hi - 0.06 * span
        if inside:
            crowded = is_time_axis and any(0 < rx - tx < 0.04 * span for rx in rest_x)
            ticks_rows.append(
                {X: tx, CT: tct, "axis": axis_name, "side": crowded, "label": f"{k * tick_step:g}".replace("-", "−")}
            )
tilt_ticks = pd.DataFrame(ticks_rows, columns=[X, CT, "axis", "side", "label"])
tick_marks = (
    alt.Chart(tilt_ticks)
    .mark_point(shape="circle", filled=True, size=38, color=IMPRINT_PALETTE[0], opacity=1)
    .encode(x=x_enc, y=y_enc)
)
# ct′ labels sit right of the axis, or up-left where a rest worldline runs just to the right;
# x′ labels sit below, shifted left
tick_labels = alt.layer(
    *[
        alt.Chart(tilt_ticks[(tilt_ticks["axis"] == axis_name) & (tilt_ticks["side"] == side)])
        .mark_text(
            color=PAGE_BG if halo else IMPRINT_PALETTE[0],
            stroke=PAGE_BG if halo else None,
            strokeWidth=4 if halo else 0,
            strokeJoin="round",
            fontSize=11,
            fontWeight="bold",
            align=align,
            dx=dx,
            dy=dy,
        )
        .encode(x=x_enc, y=y_enc, text="label:N")
        for halo in (True, False)
        for axis_name, side, align, dx, dy in (
            ("ct′", True, "right", -9, -6),
            ("ct′", False, "left", 8, 4),
            ("x′", True, "center", -7, 16),
            ("x′", False, "center", -7, 16),
        )
    ]
)

# Events in both observers' coordinates, every primed number computed from the boost
events = df[~is_path].copy()
events["xp"] = GAMMA * (events[X] - BETA * events[CT])
events["ctp"] = GAMMA * (events[CT] - BETA * events[X])
off_axes = events[
    (events[X].abs() > EPS) & (events[CT].abs() > EPS) & (events["xp"].abs() > EPS) & (events["ctp"].abs() > EPS)
]

# Lines of simultaneity for the moving observer: one band parallel to x′ through events with one ct′
same_time = events.assign(ctp_key=events["ctp"].round(6)).groupby("ctp_key", sort=False).filter(lambda g: len(g) > 1)
simul_rows = []
for ctp in same_time["ctp"].round(6).unique():
    (ax0, act0), (ax1, act1) = boost(-far, ctp), boost(far, ctp)
    simul_rows.append({X: ax0, CT: act0, "x_end": ax1, "ct_end": act1, "label": f"same ct′ = {fmt(ctp)}"})
simul = pd.DataFrame(simul_rows, columns=[X, CT, "x_end", "ct_end", "label"])
simul_layer = (
    alt.Chart(simul)
    .mark_rule(color=IMPRINT_PALETTE[0], strokeWidth=9, opacity=0.22, clip=True)
    .encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)
simul_tag_rows = []
for ctp, lab in zip(same_time["ctp"].round(6).unique(), simul["label"], strict=False):
    tag_x = max(-ctp / (GAMMA * BETA) + 0.12, x_lo + 0.04 * span)  # where the band leaves the x axis
    simul_tag_rows.append({X: tag_x, CT: BETA * tag_x + ctp / GAMMA, "label": lab})
simul_tag = pd.DataFrame(simul_tag_rows, columns=[X, CT, "label"])
simul_tag_layer = (
    alt.Chart(simul_tag)
    .mark_text(
        color=IMPRINT_PALETTE[0],
        fontSize=11,
        fontStyle="italic",
        align="left",
        dy=-12,
        angle=360 - float(np.degrees(np.arctan(BETA))),
    )
    .encode(x=x_enc, y=y_enc, text="label:N")
)

# Dashed lines from each off-axis event to the tilted axes, ending at its x′ and ct′
dash_rows = []
for _, ev in off_axes.iterrows():
    on_ct_axis = boost(0.0, ev["ctp"])
    on_x_axis = boost(ev["xp"], 0.0)
    dash_rows.append({X: ev[X], CT: ev[CT], "x_end": on_ct_axis[0], "ct_end": on_ct_axis[1]})
    dash_rows.append({X: ev[X], CT: ev[CT], "x_end": on_x_axis[0], "ct_end": on_x_axis[1]})
dashes = pd.DataFrame(dash_rows, columns=[X, CT, "x_end", "ct_end"])
dash_layer = (
    alt.Chart(dashes)
    .mark_rule(color=IMPRINT_PALETTE[0], strokeWidth=2, strokeDash=[7, 5], clip=True)
    .encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)

# Worldlines in step order; the one along the ct′ axis is the moving observer and takes brand green
worldlines = df[is_path].sort_values([OBJECT, STEP], kind="stable")
groups = list(worldlines.groupby(OBJECT, sort=False))
names = [n for n, _ in groups]
on_ct_prime = {n: bool(np.allclose(g[X], BETA * g[CT], atol=EPS * span * 1e3)) for n, g in groups}
on_ct_upright = {n: bool(np.allclose(g[X], 0.0, atol=EPS * span * 1e3)) for n, g in groups}
others = [n for n in names if not on_ct_prime[n]]
wl_color = {
    n: (IMPRINT_PALETTE[0] if on_ct_prime[n] else WORLDLINE_COLORS[others.index(n) % len(WORLDLINE_COLORS)])
    for n in names
}
wl_width = {n: (5.5 if (on_ct_prime[n] or on_ct_upright[n]) else 4.0) for n in names}
wl_label = {n: (f"{n}\nv = {BETA:g}c" if on_ct_prime[n] else n) for n in names}
worldlines = worldlines.assign(
    color=worldlines[OBJECT].map(wl_color),
    width=worldlines[OBJECT].map(wl_width),
    label=worldlines[OBJECT].map(wl_label),
)
worldline_layer = (
    alt.Chart(worldlines)
    .mark_line(strokeCap="round", clip=True)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail(OBJECT.translate(ESCAPE), type="nominal"),
        order=alt.Order(STEP.translate(ESCAPE), type="quantitative"),
        color=alt.Color("color:N", scale=None),
        strokeWidth=alt.StrokeWidth("width:Q", scale=None),
        tooltip=[alt.Tooltip(OBJECT.translate(ESCAPE), title=OBJECT)],
    )
)

# Direct labels at the late end of each worldline; a rest worldline whose late end the ct′ axis
# passes within a label's width to the right takes its label at the early end instead
wl_ends = worldlines.dropna(subset=[OBJECT]).groupby(OBJECT, sort=False).tail(1)
wl_starts = worldlines.dropna(subset=[OBJECT]).groupby(OBJECT, sort=False).head(1)
crossed = [
    (not on_ct_prime[n]) and 0 < BETA * ct_end - x_end < 0.2 * span
    for n, x_end, ct_end in zip(wl_ends[OBJECT], wl_ends[X], wl_ends[CT], strict=True)
]
wl_ends = pd.DataFrame(
    [
        (starts if c else ends)
        for c, (_, starts), (_, ends) in zip(crossed, wl_starts.iterrows(), wl_ends.iterrows(), strict=True)
    ]
)
wl_ends = wl_ends.assign(moving=[on_ct_prime[n] for n in wl_ends[OBJECT]])
wl_label_layer = (
    alt.Chart(wl_ends[~wl_ends["moving"]])
    .mark_text(fontSize=13, fontWeight="bold", align="left", dx=9, dy=-2)
    .encode(x=x_enc, y=y_enc, text="label:N", color=alt.Color("color:N", scale=None))
) + (
    alt.Chart(wl_ends[wl_ends["moving"]])
    .mark_text(fontSize=13, fontWeight="bold", align="right", dx=-14, dy=-22, lineBreak="\n")
    .encode(x=x_enc, y=y_enc, text="label:N", color=alt.Color("color:N", scale=None))
)

# Event markers and two-observer labels
events = events.assign(
    line1=events[OBJECT],
    line2=[f"(x, ct) = ({fmt(a)}, {fmt(b)})" for a, b in zip(events[X], events[CT], strict=True)],
    line3=[f"(x′, ct′) = ({fmt(a)}, {fmt(b)})" for a, b in zip(events["xp"], events["ctp"], strict=True)],
)
event_points = (
    alt.Chart(events)
    .mark_point(shape="diamond", filled=True, size=260, color=INK, stroke=PAGE_BG, strokeWidth=1.5, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip("line1:N", title="Event"),
            alt.Tooltip("line2:N", title="Upright"),
            alt.Tooltip("line3:N", title="Moving observer"),
        ],
    )
)
# Events at x < 0: label just left of the ct axis and above the event, where the future cone is
# wide enough to keep the light line off the text; for the others, right of the event just below
# the x′ axis, clear of the tilted axes and the light line
LIFT = 0.17 * span
label_ct = np.where(events[X] < 0, events[CT] + LIFT, BETA * events[X] - 0.05 * span)
label_x = np.where(events[X] < 0, 0.0, events[X])
event_labels = events.copy()
event_labels[CT] = label_ct
event_labels[X] = label_x
# Thin leaders from the lifted labels down to their events
leaders = events[events[X] < 0].assign(x_end=lambda d: d[X], ct_end=lambda d: d[CT] + LIFT - 0.025 * span)
leaders[CT] = leaders[CT] + 0.015 * span
# Right-hand labels stay put; their leader runs down just right of the event's worldline
side = events[events[X] >= 0]
side_leaders = pd.DataFrame(
    {
        X: side[X] + 0.01 * span,
        CT: side[CT] - 0.03 * span,
        "x_end": side[X] + 0.01 * span,
        "ct_end": label_ct[(events[X] >= 0).to_numpy()],
    }
)
leader_layer = (
    alt.Chart(pd.concat([leaders[[X, CT, "x_end", "ct_end"]], side_leaders]))
    .mark_rule(color=INK_SOFT, strokeWidth=1)
    .encode(x=x_enc, y=y_enc, x2=x2_enc, y2=y2_enc)
)
event_text = alt.layer(
    *[
        alt.Chart(event_labels[(events[X] < 0) == left])
        .mark_text(
            fontSize=12,
            align="right" if left else "left",
            dx=-12 if left else 10,
            dy=dy if left else dy + 30,
            color=PAGE_BG if halo else INK,
            stroke=PAGE_BG if halo else None,
            strokeWidth=4 if halo else 0,
            strokeJoin="round",
            fontWeight=weight,
        )
        .encode(x=x_enc, y=y_enc, text=f"{field}:N")
        for halo in (True, False)
        for left in (True, False)
        for field, dy, weight in (("line1", -30, "bold"), ("line2", -15, "normal"), ("line3", 0, "normal"))
    ]
)

title = "line-spacetime-minkowski · python · altair · anyplot.ai"
chart = (
    alt.layer(
        cone_layer,
        region_layer,
        upright_layer,
        light_layer,
        light_label_layer,
        simul_layer,
        simul_tag_layer,
        tilted_layer,
        dash_layer,
        tick_marks,
        tilted_name_layer,
        worldline_layer,
        tick_labels,
        wl_label_layer,
        leader_layer,
        event_points,
        event_text,
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 10, "right": 28, "top": 10, "bottom": 10},
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.08,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
    )
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
