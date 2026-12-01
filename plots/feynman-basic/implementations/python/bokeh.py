"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import time
from pathlib import Path

import numpy as np
from bokeh.io import output_file, save
from bokeh.models import Arrow, Label, NormalHead, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, positions 1-4
FERMION_COLOR = "#009E73"  # pos 1: brand green  — fermion lines (e, μ, b quarks)
PHOTON_COLOR = "#C475FD"  # pos 2: lavender     — wavy photon/Z propagators
BOSON_COLOR = "#4467A3"  # pos 3: blue         — dashed scalar Higgs
GLUON_COLOR = "#BD8233"  # pos 4: ochre        — curly gluon radiation

TYPE_COLORS = {"fermion": FERMION_COLOR, "photon": PHOTON_COLOR, "boson": BOSON_COLOR, "gluon": GLUON_COLOR}

# Data: gluon fusion gg → H → γγ — two gluons enter a top-quark triangle (a, b, c),
# a Higgs line joins it to a second top-quark triangle (d, e, f), two photons leave.
# Schematic coordinates (x: 0.5–14.3, y: 0.8–6.6); time runs left to right
va = (3.5, 5.2)  # g + t + t vertex (gluon 1 enters)
vb = (3.5, 2.2)  # g + t + t vertex (gluon 2 enters)
vc = (6.0, 3.7)  # t + t + H vertex
vd = (8.8, 3.7)  # H + t + t vertex
ve = (11.3, 5.2)  # t + t + γ vertex (photon 1 leaves)
vf = (11.3, 2.2)  # t + t + γ vertex (photon 2 leaves)
vertices = [va, vb, vc, vd, ve, vf]

# "side" picks which flank of the line carries its label: +1 left of the direction of travel, -1 right
propagators = [
    # Gluons (curly)
    {"start": (0.5, 6.6), "end": va, "type": "gluon", "label": "g", "side": 1},
    {"start": (0.5, 0.8), "end": vb, "type": "gluon", "label": "g", "side": -1},
    # First top-quark loop: the arrows run clockwise a → c → b → a
    {"start": va, "end": vc, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    {"start": vc, "end": vb, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    {"start": vb, "end": va, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    # Scalar Higgs (dashed)
    {"start": vc, "end": vd, "type": "boson", "label": "H", "side": 1},
    # Second top-quark loop: the arrows run clockwise d → e → f → d
    {"start": vd, "end": ve, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    {"start": ve, "end": vf, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    {"start": vf, "end": vd, "type": "fermion", "label": "t", "arrow": "forward", "side": 1},
    # Photons (wavy)
    {"start": ve, "end": (14.3, 6.6), "type": "photon", "label": "γ", "side": 1},
    {"start": vf, "end": (14.3, 0.8), "type": "photon", "label": "γ", "side": -1},
]

# Plot
# Canvas — 3200×1800 (landscape), title 43 chars < 67 baseline so no size scaling
title_str = "feynman-basic · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_range=Range1d(-0.5, 15.5),
    y_range=Range1d(-2.1, 9.0),
    toolbar_location=None,
    min_border_top=110,
    min_border_bottom=100,
    min_border_left=100,
    min_border_right=80,
)

p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

# Draw propagators
for prop in propagators:
    x0, y0 = prop["start"]
    x1, y1 = prop["end"]
    dx, dy = x1 - x0, y1 - y0
    length = np.sqrt(dx**2 + dy**2)
    color = TYPE_COLORS[prop["type"]]
    perp_x, perp_y = -dy / length * prop["side"], dx / length * prop["side"]

    if prop["type"] == "fermion":
        p.line([x0, x1], [y0, y1], line_width=5, color=color)
        # Directional arrow at midpoint (forward = particle, backward = antiparticle)
        mid_x, mid_y = (x0 + x1) / 2, (y0 + y1) / 2
        off = 0.28
        sign = -1 if prop.get("arrow") == "backward" else 1
        sx, sy = mid_x - sign * off * dx / length, mid_y - sign * off * dy / length
        ex, ey = mid_x + sign * off * dx / length, mid_y + sign * off * dy / length
        p.add_layout(
            Arrow(
                end=NormalHead(size=30, fill_color=color, line_color=color),
                x_start=sx,
                y_start=sy,
                x_end=ex,
                y_end=ey,
                line_width=0,
                line_alpha=0,
            )
        )

    elif prop["type"] == "photon":
        n_waves = max(6, int(length * 3.5))
        t = np.linspace(0, 1, 600)
        wave = 0.22 * np.sin(2 * np.pi * n_waves * t)
        p.line(
            (x0 + t * dx + wave * perp_x).tolist(), (y0 + t * dy + wave * perp_y).tolist(), line_width=5, color=color
        )

    elif prop["type"] == "gluon":
        n_coils = max(5, int(length * 3.5))
        t = np.linspace(0, 1, 1400)
        angle = 2 * np.pi * n_coils * t
        taper = np.minimum(t * 5, 1.0) * np.minimum((1 - t) * 5, 1.0)
        # Trochoid: the backward step (0.17) exceeds the pitch, so the curve closes into loops
        along = t * length - 0.17 * np.sin(angle) * taper
        across = 0.13 * (1 - np.cos(angle)) * taper
        p.line(
            (x0 + along * dx / length + across * perp_x).tolist(),
            (y0 + along * dy / length + across * perp_y).tolist(),
            line_width=4,
            color=color,
        )

    elif prop["type"] == "boson":
        p.line([x0, x1], [y0, y1], line_width=7, color=color, line_dash=[28, 14])

    # Particle label — offset perpendicular to the propagator
    mid_x, mid_y = (x0 + x1) / 2, (y0 + y1) / 2
    p.add_layout(
        Label(
            x=mid_x + 0.45 * perp_x,
            y=mid_y + 0.45 * perp_y,
            text=prop["label"],
            text_font_size="34pt",
            text_font_style="italic",
            text_color=INK,
            text_align="center",
            text_baseline="middle",
        )
    )

# Vertex dots (page-colored halo)
verts_x = [v[0] for v in vertices]
verts_y = [v[1] for v in vertices]
p.scatter(verts_x, verts_y, size=28, color=INK, line_color=PAGE_BG, line_width=4)

# Legend — top centre, above the Higgs line and clear of both triangles
p.quad(
    left=5.6, right=9.6, bottom=5.5, top=8.7, fill_color=ELEVATED_BG, line_color=INK_SOFT, line_width=1, line_alpha=0.5
)

legend_entries = [
    ("fermion (top)", FERMION_COLOR, "solid"),
    ("photon (γ)", PHOTON_COLOR, "wavy"),
    ("Higgs (H)", BOSON_COLOR, "dashed"),
    ("gluon", GLUON_COLOR, "curly"),
]
leg_x0, leg_len = 5.9, 0.9
for i, (name, color, style) in enumerate(legend_entries):
    y = 8.2 - i * 0.7
    lx1 = leg_x0 + leg_len

    if style == "solid":
        p.line([leg_x0, lx1], [y, y], line_width=5, color=color)
        p.add_layout(
            Arrow(
                end=NormalHead(size=22, fill_color=color, line_color=color),
                x_start=leg_x0 + 0.22,
                y_start=y,
                x_end=lx1 - 0.08,
                y_end=y,
                line_width=0,
                line_alpha=0,
            )
        )
    elif style == "wavy":
        t_l = np.linspace(0, 1, 200)
        p.line(
            (leg_x0 + t_l * leg_len).tolist(),
            (y + 0.10 * np.sin(2 * np.pi * 4 * t_l)).tolist(),
            line_width=5,
            color=color,
        )
    elif style == "curly":
        t_l = np.linspace(0, 1, 400)
        al = 2 * np.pi * 3 * t_l
        tap = np.minimum(t_l * 5, 1.0) * np.minimum((1 - t_l) * 5, 1.0)
        along_l = t_l * leg_len - 0.12 * np.sin(al) * tap
        p.line(
            (leg_x0 + along_l).tolist(), (y - 0.09 + 0.09 * (1 - np.cos(al)) * tap).tolist(), line_width=4, color=color
        )
    elif style == "dashed":
        p.line([leg_x0, lx1], [y, y], line_width=7, color=color, line_dash=[16, 8])

    p.add_layout(
        Label(
            x=lx1 + 0.18,
            y=y,
            text=name,
            text_font_size="28pt",
            text_color=INK_SOFT,
            text_align="left",
            text_baseline="middle",
        )
    )

# Time axis arrow along the bottom
p.add_layout(
    Arrow(
        end=NormalHead(size=24, fill_color=INK_MUTED, line_color=INK_MUTED),
        x_start=2.0,
        y_start=-1.1,
        x_end=12.0,
        y_end=-1.1,
        line_width=3,
        line_color=INK_MUTED,
    )
)
p.add_layout(
    Label(
        x=7.0,
        y=-1.3,
        text="time",
        text_font_size="28pt",
        text_color=INK_MUTED,
        text_align="center",
        text_baseline="top",
    )
)

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Inject CSS reset so the figure starts at y=0 with no body margins
html_path = Path(f"plot-{THEME}.html")
html_src = html_path.read_text()
css_reset = f"<style>html,body{{margin:0;padding:0;overflow:hidden;background:{PAGE_BG}}}</style>"
html_path.write_text(html_src.replace("<head>", f"<head>{css_reset}"))

# Screenshot with headless Chrome — set outer window to 3200×1939 so that
# the inner viewport (after Chrome's 139px internal overhead) is exactly 3200×1800.
W, H = 3200, 1800
OUTER_H = 1939  # W × (H + 139px Chrome overhead) = correct inner viewport of H
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{OUTER_H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, OUTER_H)
driver.get(f"file://{html_path.resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
