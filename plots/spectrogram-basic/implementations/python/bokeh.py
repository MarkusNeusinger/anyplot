"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, FixedTicker, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from scipy import signal
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Imprint sequential ramp for fields (colored cells that fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
IMPRINT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
SIGNAL = "Amplitude"  # role: signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate

# Constants
WINDOW_S = 1.3  # analysis window in seconds
HOP_S = 0.325  # step between neighbouring windows in seconds
ROW_HZ = 0.2  # frequency spacing of the rows (zero-padded FFT)
DB_LOW, DB_HIGH = -50, 0  # color range in dB re peak
CALL_S = 1.0  # duration of one call
CALL_HZ = (23.0, 18.0)  # a call falls from the first to the second pitch
TITLE = "Calls of a Fin Whale · spectrogram-basic · python · bokeh · anyplot.ai"

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# An invented two-minute recording of a fin whale: eight 20 Hz calls over sea noise that grows toward low pitches
rng = np.random.default_rng(42)
sample_rate = 80
duration = 120.0
t = np.arange(int(sample_rate * duration)) / sample_rate
call_starts = 8.0 + np.cumsum([0, 13.0, 13.4, 12.8, 13.2, 21.0, 13.1, 12.9])  # one longer pause before call six
recording = np.zeros_like(t)
for start in call_starts:
    tau = t - start
    inside = (tau >= 0) & (tau < CALL_S)
    sweep = signal.chirp(tau[inside], CALL_HZ[0], CALL_S, CALL_HZ[1])
    recording[inside] += 40 * signal.windows.tukey(inside.sum(), 0.5) * sweep
spectrum = np.fft.rfft(rng.standard_normal(len(t)))
spectrum /= 1 + np.fft.rfftfreq(len(t), 1 / sample_rate) / 6  # sea noise: stronger at low frequencies
recording += np.fft.irfft(spectrum, len(t))
df = pd.DataFrame({TIME: t, SIGNAL: recording, SAMPLE_RATE: sample_rate})

# Plot: reads only df and the constants above
fs = df[SAMPLE_RATE].iloc[0]
nperseg = round(WINDOW_S * fs)
frequencies, times, Sxx = signal.spectrogram(
    df[SIGNAL].to_numpy(),
    fs=fs,
    nperseg=nperseg,
    noverlap=nperseg - round(HOP_S * fs),
    nfft=round(fs / ROW_HZ),
    scaling="density",
)
Sxx_db = 10 * np.log10(Sxx / Sxx.max() + 1e-12)  # dB re peak
dt, dfreq = times[1] - times[0], frequencies[1] - frequencies[0]

title_size = round(50 * min(1.0, 67 / len(TITLE)))

p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=TIME,
    y_axis_label="Frequency (Hz)",
    x_range=(df[TIME].min(), df[TIME].max() + 1 / fs),
    y_range=(frequencies.min(), frequencies.max()),
    tools="",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=DB_LOW, high=DB_HIGH)

image = p.image(
    image=[Sxx_db],
    x=times[0] - dt / 2,
    y=frequencies[0],
    dw=len(times) * dt,
    dh=frequencies[-1] - frequencies[0],
    color_mapper=color_mapper,
    level="image",
)

# Hover text as large as the tick labels
p.add_tools(
    HoverTool(
        renderers=[image],
        tooltips=(
            "<div style='font-size:34pt; padding:6px'>"
            "Time: $x{0.0} s<br>Frequency: $y{0.0} Hz<br>Power: @image{0.0} dB re peak</div>"
        ),
    )
)

color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=FixedTicker(ticks=list(range(DB_LOW, DB_HIGH + 1, 10))),
    label_standoff=20,
    border_line_color=INK_SOFT,
    title="Power (dB re peak)",
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    bar_line_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    width=70,
    padding=30,
)
p.add_layout(color_bar, "right")

# Style
p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with Selenium
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
