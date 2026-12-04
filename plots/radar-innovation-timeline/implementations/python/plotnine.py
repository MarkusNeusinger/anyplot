""" anyplot.ai
radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 78/100 | Updated: 2026-12-04
"""

import math
import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_fill_identity,
    scale_size_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint theme-adaptive chrome
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the four time horizons, nearest first (an ordered scale)
RINGS = ["Adopt", "Trial", "Assess", "Hold"]
ARC_TOTAL = 1.5 * math.pi  # 270 degrees, open at the bottom
ARC_START = -math.pi / 4
# Ring fills: steps of the Imprint diverging marks ramp, green pole on Adopt, red pole on Hold
RING_POLES = ["#009E73", "#6B6A63" if THEME == "light" else "#686762", "#AE3030"]
RING_FILL_ALPHA = 0.22 if THEME == "light" else 0.32

# Column constants
NAME = "Innovation"  # role: name
SECTOR = "Sector"  # role: sector
RING = "Time horizon"  # role: ring
POSITION = "Position in sector"  # role: x_angle

# Data: replace this block with your own table, for example df = pd.read_csv("radar.csv")
df = pd.DataFrame(
    [
        # AI & ML
        ("RAG Pipelines", "AI & ML", "Adopt", 0.20),
        ("LLM Inference Opt.", "AI & ML", "Adopt", 0.85),
        ("Multimodal LLMs", "AI & ML", "Trial", 0.35),
        ("AI Agent Frameworks", "AI & ML", "Trial", 0.80),
        ("Causal AI Systems", "AI & ML", "Assess", 0.35),
        ("Neural Arch. Search", "AI & ML", "Assess", 0.75),
        ("Quantum ML", "AI & ML", "Hold", 0.50),
        # Sustainability
        ("Carbon Accounting SW", "Sustainability", "Adopt", 0.30),
        ("Energy Analytics", "Sustainability", "Adopt", 0.80),
        ("ESG Data Platforms", "Sustainability", "Trial", 0.25),
        ("Green Code Standards", "Sustainability", "Trial", 0.75),
        ("Carbon-Aware Compute", "Sustainability", "Assess", 0.50),
        ("Atmospheric CO2 Tech", "Sustainability", "Hold", 0.50),
        # Biotech
        ("mRNA Therapeutics", "Biotech", "Adopt", 0.30),
        ("CRISPR Diagnostics", "Biotech", "Adopt", 0.80),
        ("Synthetic Biology", "Biotech", "Trial", 0.20),
        ("Lab-Grown Proteins", "Biotech", "Trial", 0.75),
        ("Organoid Platforms", "Biotech", "Assess", 0.30),
        ("Xenotransplantation", "Biotech", "Assess", 0.80),
        ("Age-Reversal Therapy", "Biotech", "Hold", 0.50),
        # Infrastructure
        ("Platform Engineering", "Infrastructure", "Adopt", 0.50),
        ("eBPF Observability", "Infrastructure", "Trial", 0.25),
        ("GitOps at Scale", "Infrastructure", "Trial", 0.75),
        ("Confidential Comput.", "Infrastructure", "Assess", 0.30),
        ("Edge AI Chips", "Infrastructure", "Assess", 0.75),
        ("Photonic Computing", "Infrastructure", "Hold", 0.50),
    ],
    columns=[NAME, SECTOR, RING, POSITION],
)

# Plot
sectors = df[SECTOR].unique().tolist()
n_rings = len(RINGS)
sec_span = ARC_TOTAL / len(sectors)
sec_start = {s: ARC_START + i * sec_span for i, s in enumerate(sectors)}
# Sector colors: blue, green, rose, ochre first (tech, nature, life sciences, industry), then the rest of Imprint
SECTOR_ORDER = [2, 0, 6, 3, 1, 5, 7, 4]
sec_color = {s: IMPRINT_PALETTE[SECTOR_ORDER[i % len(SECTOR_ORDER)]] for i, s in enumerate(sectors)}

# Ring geometry: equal-width bands around a small hub
r_in = [0.75 + 1.5 * i for i in range(n_rings)]
r_out = [r + 1.5 for r in r_in]
r_mid = [r + 0.75 for r in r_in]
ramp = np.array([[int(pole[c : c + 2], 16) for c in (1, 3, 5)] for pole in RING_POLES])
ring_fill = [
    "#" + "".join(f"{int(round(np.interp(t, [0, 0.5, 1], ramp[:, k]))):02X}" for k in range(3))
    for t in np.linspace(0, 1, n_rings)
]

# Marker positions: given angle inside the sector, small seeded radial spread inside the ring
rng = np.random.default_rng(42)
pad = sec_span * 0.15
ring_idx = df[RING].map({r: i for i, r in enumerate(RINGS)})
angle = df[SECTOR].map(sec_start) + pad + df[POSITION] * (sec_span - 2 * pad)
radius = ring_idx.map(dict(enumerate(r_mid))) + rng.uniform(-0.18, 0.18, len(df))
pts = pd.DataFrame(
    {
        "name": df[NAME],
        "sector": df[SECTOR],
        "ring": pd.Categorical(df[RING], categories=RINGS, ordered=True),
        "x": radius * np.cos(angle),
        "y": radius * np.sin(angle),
    }
)

# Ring fills (annular wedges: outer arc, then the inner arc reversed)
arc = np.linspace(ARC_START, ARC_START + ARC_TOTAL, 150)
fill_df = pd.concat(
    [
        pd.DataFrame(
            {
                "x": np.r_[r_out[i] * np.cos(arc), r_in[i] * np.cos(arc[::-1])],
                "y": np.r_[r_out[i] * np.sin(arc), r_in[i] * np.sin(arc[::-1])],
                "ring_g": ring_name,
                "fc": ring_fill[i],
            }
        )
        for i, ring_name in enumerate(RINGS)
    ]
)

# Ring boundary arcs and sector spokes
bounds = r_in + [r_out[-1]]
circ_df = pd.concat([pd.DataFrame({"x": rb * np.cos(arc), "y": rb * np.sin(arc), "r": rb}) for rb in bounds])
spoke_angles = np.array([ARC_START + i * sec_span for i in range(len(sectors) + 1)])
spoke_df = pd.DataFrame(
    {
        "x1": r_in[0] * np.cos(spoke_angles),
        "y1": r_in[0] * np.sin(spoke_angles),
        "x2": r_out[-1] * np.cos(spoke_angles),
        "y2": r_out[-1] * np.sin(spoke_angles),
    }
)

# Sector headers along the outer edge
mid_angles = np.array([sec_start[s] + sec_span / 2 for s in sectors])
head_r = r_out[-1] + 1.5
slbl_df = pd.DataFrame({"label": sectors, "x": head_r * np.cos(mid_angles), "y": head_r * np.sin(mid_angles)})

# Ring names in the open gap at the bottom of the arc
rlbl_df = pd.DataFrame({"label": RINGS, "x": 0.0, "y": -np.array(r_mid)})

# Item labels: beside the marker, on the outer side, then nudged vertically until clear
# of other labels, markers and sector headers (data marks never move)
CHAR_W, LABEL_H, GAP = 0.31, 0.72, 0.5
lab = pts.dropna(subset=["name", "x", "y"]).reset_index(drop=True)
pts = lab.copy()
lab[["x", "y"]] = lab[["x", "y"]].astype(float)
right = lab["x"] >= 0
lab["lx"] = np.where(right, lab["x"] + GAP, lab["x"] - GAP)
lab["ha"] = np.where(right, "left", "right")
lab["w"] = lab["name"].astype(str).str.len().astype(float) * CHAR_W
lab["x0"] = np.where(right, lab["lx"], lab["lx"] - lab["w"])
lab["x1"] = lab["x0"] + lab["w"]
obstacles = [(r.x - 0.35, r.x + 0.35, r.y - 0.35, r.y + 0.35) for r in pts.itertuples()]
obstacles += [(h.x - 1.5, h.x + 1.5, h.y - 0.4, h.y + 0.4) for h in slbl_df.itertuples()]
ly = lab["y"].to_numpy().copy()
for _ in range(60):
    moved = False
    for i in range(len(lab)):
        for j in range(i + 1, len(lab)):
            if lab["x1"].iloc[i] > lab["x0"].iloc[j] and lab["x1"].iloc[j] > lab["x0"].iloc[i]:
                dy = ly[j] - ly[i]
                if abs(dy) < LABEL_H:
                    shift = (LABEL_H - abs(dy)) / 2 + 0.01
                    sgn = 1 if dy >= 0 else -1
                    ly[i] -= sgn * shift
                    ly[j] += sgn * shift
                    moved = True
        own = (pts["x"].iloc[i], pts["y"].iloc[i])
        for ox0, ox1, oy0, oy1 in obstacles:
            if (ox0 + ox1) / 2 == own[0] and (oy0 + oy1) / 2 == own[1]:
                continue
            if (
                lab["x1"].iloc[i] > ox0
                and ox1 > lab["x0"].iloc[i]
                and abs(ly[i] - (oy0 + oy1) / 2) < LABEL_H / 2 + 0.35
            ):
                ly[i] += 0.12 if ly[i] >= (oy0 + oy1) / 2 else -0.12
                moved = True
    ly = np.clip(ly, pts["y"].to_numpy() - 0.9, pts["y"].to_numpy() + 0.9)
    if not moved:
        break
lab["ly"] = ly

plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", group="ring_g", fill="fc"), data=fill_df, size=0, alpha=RING_FILL_ALPHA)
    + scale_fill_identity()
    + geom_path(aes(x="x", y="y", group="r"), data=circ_df, color=INK_MUTED, size=0.3)
    + geom_segment(aes(x="x1", y="y1", xend="x2", yend="y2"), data=spoke_df, color=INK_MUTED, size=0.3)
    + geom_point(aes(x="x", y="y", size="ring"), data=pts, color=PAGE_BG, stroke=0.8, alpha=0.9)
    + geom_point(aes(x="x", y="y", color="sector", size="ring", alpha="ring"), data=pts)
    + scale_size_manual(values=[5.5, 4.8, 4.2, 3.6])
    + scale_alpha_manual(values=[1.0, 1.0, 0.95, 0.9])
    + geom_text(aes(x="lx", y="ly", label="name", ha="ha"), data=lab, size=3.3, va="center", color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=slbl_df, size=3.2, fontweight="bold", color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=rlbl_df, size=3.0, fontweight="bold", color=INK_SOFT)
    + scale_color_manual(values=sec_color, name=SECTOR, limits=sectors)
    + guides(color=guide_legend(nrow=1, override_aes={"size": 5}), size=False, alpha=False)
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-r_out[-1] - 3.4, r_out[-1] + 3.4))
    + scale_y_continuous(limits=(-r_mid[-1] - 0.9, r_out[-1] + 1.9))
    + labs(
        title="radar-innovation-timeline · python · plotnine · anyplot.ai",
        subtitle="Inner rings → near-term adoption  ·  Outer rings → future exploration",
    )
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        plot_subtitle=element_text(size=8, ha="center", color=INK_SOFT, style="italic"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
