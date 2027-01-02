"""anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import plotly.graph_objects as go


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
LABEL_BG = "rgba(255,253,246,0.85)" if THEME == "light" else "rgba(36,36,32,0.85)"

# Imprint palette — one hue family per psychrometric property (theme-independent)
SAT = "#009E73"  # brand green — saturation curve (ALWAYS first series)
RH = (68, 103, 163)  # #4467A3 blue — relative-humidity curves
# RH *labels* get a brighter blue in dark theme so they read as crisply as the
# cyan/ochre labels against the near-black surface (curve color stays identical).
RH_LABEL = RH if THEME == "light" else (143, 168, 218)  # #8FA8DA
WB = (42, 188, 205)  # #2ABCCD cyan — wet-bulb lines
ENTH = (189, 130, 51)  # #BD8233 ochre — enthalpy lines
VOL = (196, 117, 253)  # #C475FD lavender — specific-volume lines
PROC = "#AE3030"  # matte red — highlighted HVAC process (semantic emphasis)
COMFORT = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted neutral — context region

# Constants
P_ATM = 101325  # Pa, standard sea-level atmosphere
T_MIN, T_MAX = -10, 50  # dry-bulb range of the chart, deg C
W_MAX = 30.0  # y-axis ceiling, g/kg dry air
COMFORT_T = (20.0, 26.0)  # ASHRAE comfort zone, dry-bulb range
COMFORT_RH = (0.30, 0.60)  # ASHRAE comfort zone, relative-humidity range
PROCESS_STATES = [(32.0, 0.60), (13.0, 0.95)]  # (dry-bulb, RH): hot air in, coil-leaving air near saturation

# Data: saturation pressure over a fine dry-bulb grid (ASHRAE 2017 Ch.1), computed once,
# then np.interp reuses it everywhere instead of re-deriving the formula per loop.
t_fine = np.linspace(T_MIN, T_MAX, 1200)
t_k = t_fine + 273.15
p_ws_fine = np.where(
    t_fine >= 0,
    np.exp(
        -5800.2206 / t_k
        + 1.3914993
        - 0.048640239 * t_k
        + 0.000041764768 * t_k**2
        - 0.000000014452093 * t_k**3
        + 6.5459673 * np.log(t_k)
    ),
    np.exp(
        -5674.5359 / t_k
        + 6.3925247
        - 0.009677843 * t_k
        + 0.00000062215701 * t_k**2
        + 2.0747825e-09 * t_k**3
        - 9.484024e-13 * t_k**4
        + 4.1635019 * np.log(t_k)
    ),
)
w_sat_fine = 0.621945 * p_ws_fine / (P_ATM - p_ws_fine) * 1000  # g/kg


# Plot
fig = go.Figure()

# --- Relative-humidity curves (10%-90%) — graduated opacity, drawn under saturation ---
# Anchor fractions chosen so RH labels fan into open pockets, clear of the
# central process path / comfort-zone / specific-volume labels (see VQ-02).
rh_label_frac = {20: 0.80, 40: 0.68, 60: 0.52, 80: 0.48}
for rh_pct in range(10, 100, 10):
    p_w = (rh_pct / 100.0) * p_ws_fine
    w = 0.621945 * p_w / (P_ATM - p_w) * 1000
    mask = (w >= 0) & (w <= W_MAX)
    t_plot, w_plot = t_fine[mask], w[mask]
    h_vals = 1.006 * t_plot + (w_plot / 1000) * (2501 + 1.86 * t_plot)
    alpha = 0.30 + rh_pct * 0.0035
    fig.add_trace(
        go.Scatter(
            x=t_plot,
            y=w_plot,
            mode="lines",
            line={"color": f"rgba({RH[0]},{RH[1]},{RH[2]},{alpha:.2f})", "width": 2.0},
            showlegend=False,
            legendgroup="rh",
            customdata=np.column_stack([h_vals, np.full_like(t_plot, rh_pct)]),
            hovertemplate=(
                "<b>%{customdata[1]:.0f}% RH</b><br>"
                "Dry-Bulb: %{x:.1f} °C<br>"
                "Humidity Ratio: %{y:.2f} g/kg<br>"
                "Enthalpy: %{customdata[0]:.1f} kJ/kg<extra></extra>"
            ),
        )
    )
    if rh_pct in rh_label_frac and len(t_plot) > 20:
        idx = int(len(t_plot) * rh_label_frac[rh_pct])
        fig.add_annotation(
            x=float(t_plot[idx]),
            y=float(w_plot[idx]),
            text=f"<b>{rh_pct}%</b>",
            showarrow=False,
            font={"size": 12, "color": f"rgb({RH_LABEL[0]},{RH_LABEL[1]},{RH_LABEL[2]})"},
            xshift=14,
            yshift=2,
            bgcolor=LABEL_BG,
            name="fam-rh",
        )

# --- Wet-bulb temperature lines (constant t_wb, labeled near the saturation end) ---
for t_wb in range(0, 35, 5):
    t_arr = np.linspace(t_wb, T_MAX, 240)
    p_ws_wb = float(np.interp(t_wb, t_fine, p_ws_fine))
    w_s_wb = 0.621945 * p_ws_wb / (P_ATM - p_ws_wb)
    w = (w_s_wb - 1.006 * (t_arr - t_wb) / (2501 + 1.86 * t_wb)) * 1000
    w_lid = np.interp(t_arr, t_fine, w_sat_fine)
    mask = (w >= 0) & (w <= W_MAX) & (w <= w_lid + 0.3)
    t_plot, w_plot = t_arr[mask], w[mask]
    if len(t_plot) > 5:
        fig.add_trace(
            go.Scatter(
                x=t_plot,
                y=w_plot,
                mode="lines",
                line={"color": f"rgba({WB[0]},{WB[1]},{WB[2]},0.75)", "width": 1.8, "dash": "dash"},
                showlegend=False,
                legendgroup="wb",
                hovertemplate=(
                    f"<b>Wet-Bulb: {t_wb} °C</b><br>"
                    "Dry-Bulb: %{x:.1f} °C<br>"
                    "Humidity Ratio: %{y:.2f} g/kg<extra></extra>"
                ),
            )
        )
        # Wet-bulb labels nudge DOWN-RIGHT (into the chart, below the saturation
        # curve) while enthalpy labels go UP-LEFT — the two families converge on
        # the curve, so opposite offsets keep their labels from stacking (VQ-02).
        fig.add_annotation(
            x=float(t_plot[0]),
            y=float(w_plot[0]),
            text=f"<b>{t_wb}°</b>",
            showarrow=False,
            font={"size": 11, "color": f"rgb({WB[0]},{WB[1]},{WB[2]})"},
            xshift=18,
            yshift=-16,
            bgcolor=LABEL_BG,
            name="fam-wb",
        )

# --- Constant-enthalpy lines (kJ/kg), labeled at the upper-left saturation end ---
for h in range(20, 120, 10):
    t_arr = np.linspace(T_MIN, T_MAX, 300)
    w = (h - 1.006 * t_arr) / (2501 + 1.86 * t_arr) * 1000
    w_lid = np.interp(t_arr, t_fine, w_sat_fine)
    mask = (w >= 0) & (w <= W_MAX) & (w <= w_lid + 0.3)
    t_plot, w_plot = t_arr[mask], w[mask]
    if len(t_plot) > 5:
        fig.add_trace(
            go.Scatter(
                x=t_plot,
                y=w_plot,
                mode="lines",
                line={"color": f"rgba({ENTH[0]},{ENTH[1]},{ENTH[2]},0.65)", "width": 1.5, "dash": "dot"},
                showlegend=False,
                legendgroup="enth",
                hovertemplate=(
                    f"<b>Enthalpy: {h} kJ/kg</b><br>"
                    "Dry-Bulb: %{x:.1f} °C<br>"
                    "Humidity Ratio: %{y:.2f} g/kg<extra></extra>"
                ),
            )
        )
        if h % 20 == 0:
            fig.add_annotation(
                x=float(t_plot[0]),
                y=float(w_plot[0]),
                text=f"<i>{h}</i>",
                showarrow=False,
                font={"size": 11, "color": f"rgb({ENTH[0]},{ENTH[1]},{ENTH[2]})"},
                xshift=-26,
                yshift=20,
                bgcolor=LABEL_BG,
                textangle=-38,
                name="fam-enth",
            )

# --- Constant specific-volume lines (m³/kg dry air) ---
vol_label_frac = {80: 0.68, 84: 0.3, 88: 0.3, 92: 0.68}
for v_100 in range(80, 96, 2):
    v = v_100 / 100.0
    t_arr = np.linspace(T_MIN, T_MAX, 300)
    w = (P_ATM * v / (287.042 * (t_arr + 273.15)) - 1) / (1 + 287.042 / 461.524) * 1000
    w_lid = np.interp(t_arr, t_fine, w_sat_fine)
    mask = (w >= 0) & (w <= W_MAX) & (w <= w_lid + 0.3)
    t_plot, w_plot = t_arr[mask], w[mask]
    if len(t_plot) > 5:
        fig.add_trace(
            go.Scatter(
                x=t_plot,
                y=w_plot,
                mode="lines",
                line={"color": f"rgba({VOL[0]},{VOL[1]},{VOL[2]},0.60)", "width": 1.5, "dash": "dashdot"},
                showlegend=False,
                legendgroup="vol",
                hovertemplate=(
                    f"<b>Specific Volume: {v:.2f} m³/kg</b><br>"
                    "Dry-Bulb: %{x:.1f} °C<br>"
                    "Humidity Ratio: %{y:.2f} g/kg<extra></extra>"
                ),
            )
        )
        if v_100 % 4 == 0:
            # Label lower-right along each line so '0.84' clears the central
            # comfort-zone / process annotations rather than sitting on them.
            idx = int(len(t_plot) * vol_label_frac[v_100])
            fig.add_annotation(
                x=float(t_plot[idx]),
                y=float(w_plot[idx]),
                text=f"{v:.2f}",
                showarrow=False,
                font={"size": 11, "color": f"rgb({VOL[0]},{VOL[1]},{VOL[2]})"},
                xshift=-10,
                yshift=10,
                bgcolor=LABEL_BG,
                textangle=-68,
                name="fam-vol",
            )

# --- Saturation curve (100% RH) — prominent upper boundary, drawn on top ---
mask_sat = w_sat_fine <= W_MAX
t_sat, w_sat = t_fine[mask_sat], w_sat_fine[mask_sat]
h_sat = 1.006 * t_sat + (w_sat / 1000) * (2501 + 1.86 * t_sat)
fig.add_trace(
    go.Scatter(
        x=t_sat,
        y=w_sat,
        mode="lines",
        line={"color": SAT, "width": 5},
        name="Saturation (100% RH)",
        customdata=np.column_stack([h_sat]),
        hovertemplate=(
            "<b>Saturation Curve</b><br>"
            "Dry-Bulb: %{x:.1f} °C<br>"
            "Humidity Ratio: %{y:.2f} g/kg<br>"
            "Enthalpy: %{customdata[0]:.1f} kJ/kg<extra></extra>"
        ),
    )
)

# --- Comfort zone (ASHRAE: 20-26 °C, 30-60% RH) ---
ct = np.array([COMFORT_T[0], COMFORT_T[1], COMFORT_T[1], COMFORT_T[0]])
crh = np.array([COMFORT_RH[0], COMFORT_RH[0], COMFORT_RH[1], COMFORT_RH[1]])
p_ws_c = np.interp(ct, t_fine, p_ws_fine)
cw = 0.621945 * (crh * p_ws_c) / (P_ATM - crh * p_ws_c) * 1000
fig.add_trace(
    go.Scatter(
        x=np.append(ct, ct[0]),
        y=np.append(cw, cw[0]),
        fill="toself",
        fillcolor="rgba(107,106,99,0.12)" if THEME == "light" else "rgba(168,167,159,0.14)",
        line={"color": COMFORT, "width": 2.5, "dash": "dash"},
        name="Comfort Zone",
        hovertemplate=(
            f"<b>ASHRAE Comfort Zone</b><br>{COMFORT_T[0]:.0f}–{COMFORT_T[1]:.0f} °C, "
            f"{COMFORT_RH[0] * 100:.0f}–{COMFORT_RH[1] * 100:.0f}% RH<extra></extra>"
        ),
    )
)
fig.add_annotation(
    x=float(np.mean(ct)),
    y=float(np.mean(cw)),
    text="<b>Comfort<br>Zone</b>",
    showarrow=False,
    font={"size": 12, "color": INK},
)

# --- HVAC process path: cooling & dehumidification (32 °C/60% RH → 24 °C/50% RH) ---
st_t = np.array([state[0] for state in PROCESS_STATES])
st_rh = np.array([state[1] for state in PROCESS_STATES])
p_ws_s = np.interp(st_t, t_fine, p_ws_fine)
st_w = 0.621945 * (st_rh * p_ws_s) / (P_ATM - st_rh * p_ws_s) * 1000
st_h = 1.006 * st_t + (st_w / 1000) * (2501 + 1.86 * st_t)
fig.add_trace(
    go.Scatter(
        x=st_t,
        y=st_w,
        mode="lines+markers",
        line={"color": PROC, "width": 4.5},
        marker={"size": 15, "color": PROC, "line": {"color": PAGE_BG, "width": 2.5}},
        name="Cooling & Dehumidification",
        customdata=np.column_stack([st_rh * 100, st_h]),
        hovertemplate=(
            "<b>State Point</b><br>"
            "Dry-Bulb: %{x:.0f} °C<br>"
            "RH: %{customdata[0]:.0f}%<br>"
            "Humidity Ratio: %{y:.1f} g/kg<br>"
            "Enthalpy: %{customdata[1]:.1f} kJ/kg<extra></extra>"
        ),
    )
)
fig.add_annotation(
    x=float(st_t[1] + 0.2 * (st_t[0] - st_t[1])),
    y=float(st_w[1] + 0.2 * (st_w[0] - st_w[1])),
    ax=float(st_t[0] - 0.2 * (st_t[0] - st_t[1])),
    ay=float(st_w[0] - 0.2 * (st_w[0] - st_w[1])),
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    showarrow=True,
    arrowhead=3,
    arrowsize=1.6,
    arrowwidth=3,
    arrowcolor=PROC,
)
fig.add_annotation(
    x=float(st_t[0]),
    y=float(st_w[0]),
    text=f"<b>{st_t[0]:.0f} °C, {st_rh[0] * 100:.0f}% RH</b>",
    showarrow=True,
    arrowhead=0,
    arrowwidth=1.5,
    arrowcolor=PROC,
    ax=48,
    ay=-34,
    font={"size": 13, "color": PROC},
    bgcolor=LABEL_BG,
    borderpad=4,
)
fig.add_annotation(
    x=float(st_t[1]),
    y=float(st_w[1]),
    text=f"<b>{st_t[1]:.0f} °C, {st_rh[1] * 100:.0f}% RH</b>",
    showarrow=True,
    arrowhead=0,
    arrowwidth=1.5,
    arrowcolor=PROC,
    ax=-28,
    ay=-62,
    font={"size": 13, "color": PROC},
    bgcolor=LABEL_BG,
    borderpad=4,
)

# --- Legend proxies for the unlabeled property families ---
for lname, lrgb, ldash, lgroup in [
    ("Relative Humidity (%)", RH, "solid", "rh"),
    ("Wet-Bulb Temp (°C)", WB, "dash", "wb"),
    ("Enthalpy (kJ/kg)", ENTH, "dot", "enth"),
    ("Specific Volume (m³/kg)", VOL, "dashdot", "vol"),
]:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="lines",
            line={"color": f"rgb({lrgb[0]},{lrgb[1]},{lrgb[2]})", "width": 2.5, "dash": ldash},
            name=lname,
            legendgroup=lgroup,
        )
    )

# --- Layout ---
axis_common = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "dtick": 5,
    "gridcolor": GRID,
    "gridwidth": 1,
    "zeroline": False,
    "showline": True,
    "linewidth": 1.5,
    "linecolor": INK_SOFT,
}
fig.update_layout(
    autosize=False,
    title={
        "text": "psychrometric-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": "Dry-Bulb Temperature (°C)", "font": {"size": 12, "color": INK}},
        "range": [T_MIN, T_MAX],
        **axis_common,
    },
    yaxis={
        "title": {"text": "Humidity Ratio (g/kg dry air)", "font": {"size": 12, "color": INK}},
        "range": [0, W_MAX],
        **axis_common,
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.01,
        "y": 0.99,
        "xanchor": "left",
        "yanchor": "top",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"size": 13, "color": INK}, "bordercolor": INK_SOFT},
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
# A legend click on a family also hides or shows that family's labels (annotations
# are not traces, so they follow the clicked group by their "fam-" name).
LEGEND_SCRIPT = """
var gd = document.getElementById('{plot_id}');
gd.on('plotly_legendclick', function(ev) {
    var trace = gd._fullData[ev.curveNumber];
    var group = trace.legendgroup;
    var show = trace.visible === 'legendonly';
    var update = {};
    (gd.layout.annotations || []).forEach(function(a, i) {
        if (a.name === 'fam-' + group) { update['annotations[' + i + '].visible'] = show; }
    });
    if (Object.keys(update).length) { Plotly.relayout(gd, update); }
    return true;
});
"""
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", post_script=LEGEND_SCRIPT)
