"""anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import importlib
import os
import sys


# Remove script directory from sys.path so `altair` resolves to the package, not this file
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
Image = importlib.import_module("PIL.Image")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for fields (colored cells that fill the plot): (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
TIME_END = "Frame end (seconds)"  # role: extra
PITCH_CLASS = "Pitch Class"  # role: pitch_class
ENERGY = "Energy"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("chroma.csv")
np.random.seed(42)

pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 120
time_seconds = np.linspace(0, 24, n_frames)
frame_width = time_seconds[1] - time_seconds[0]

# Chord templates (relative energy per pitch class)
c_major = np.array([1.0, 0.0, 0.1, 0.0, 0.8, 0.1, 0.0, 0.7, 0.0, 0.05, 0.0, 0.05])
g_major = np.array([0.1, 0.0, 0.7, 0.0, 0.05, 0.1, 0.0, 1.0, 0.0, 0.05, 0.0, 0.7])
a_minor = np.array([0.7, 0.0, 0.1, 0.0, 0.8, 0.1, 0.0, 0.05, 0.0, 1.0, 0.0, 0.05])
f_major = np.array([0.8, 0.0, 0.05, 0.0, 0.1, 1.0, 0.0, 0.05, 0.0, 0.7, 0.0, 0.05])

# Build chromagram: cycle through C -> G -> Am -> F progression
energy = np.zeros((12, n_frames))
chord_sequence = [c_major, g_major, a_minor, f_major]
frames_per_chord = n_frames // len(chord_sequence)

for i, chord in enumerate(chord_sequence):
    start = i * frames_per_chord
    end = start + frames_per_chord if i < len(chord_sequence) - 1 else n_frames
    for j in range(start, end):
        blend = np.random.uniform(0.7, 1.0)
        noise = np.random.uniform(0.0, 0.15, 12)
        energy[:, j] = chord * blend + noise

# Smooth transitions between chords
for i in range(1, n_frames):
    energy[:, i] = 0.7 * energy[:, i] + 0.3 * energy[:, i - 1]

# Normalize to 0-1
energy = energy / energy.max()

# Long-form table with frame start and end for rect rendering
df = pd.DataFrame(
    {
        TIME: np.repeat(np.round(time_seconds, 3), 12),
        TIME_END: np.repeat(np.round(time_seconds + frame_width, 3), 12),
        PITCH_CLASS: pitch_classes * n_frames,
        ENERGY: np.round(energy.T.ravel(), 3),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
t_end = df[TIME_END].max()
lo, hi = df[ENERGY].min(), df[ENERGY].max()

heatmap = (
    alt.Chart(df)
    .mark_rect()
    .encode(
        x=alt.X(
            TIME.translate(ESCAPE),
            type="quantitative",
            title=TIME,
            axis=alt.Axis(labelFontSize=12, titleFontSize=13, titlePadding=10, values=list(np.arange(0, t_end, 2))),
            scale=alt.Scale(domain=[df[TIME].min(), t_end]),
        ),
        x2=alt.X2(TIME_END.translate(ESCAPE)),
        y=alt.Y(
            PITCH_CLASS.translate(ESCAPE),
            type="nominal",
            title=PITCH_CLASS,
            sort=None,
            axis=alt.Axis(labelFontSize=12, titleFontSize=13, titlePadding=10),
        ),
        color=alt.Color(
            ENERGY.translate(ESCAPE),
            type="quantitative",
            title=ENERGY,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                titleFontSize=12,
                labelFontSize=11,
                gradientLength=280,
                gradientThickness=14,
                titlePadding=6,
                offset=10,
                direction="vertical",
            ),
        ),
        tooltip=[
            alt.Tooltip(PITCH_CLASS.translate(ESCAPE), type="nominal", title=PITCH_CLASS),
            alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", title=TIME, format=".1f"),
            alt.Tooltip(ENERGY.translate(ESCAPE), type="quantitative", title=ENERGY, format=".3f"),
        ],
    )
)

chart = (
    heatmap.properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "heatmap-chromagram · python · altair · anyplot.ai",
            subtitle="Pitch class energy · C → G → Am → F chord progression",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_MUTED,
            anchor="start",
            offset=16,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, grid=False, labelColor=INK_SOFT, titleColor=INK)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8, cornerRadius=0
    )
)

# Save PNG: 600 x 600 at scale 4 gives the canonical 2400 x 2400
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
