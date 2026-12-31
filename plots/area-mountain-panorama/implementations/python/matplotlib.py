"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1
SKY_TOP = "#E8C8A0" if THEME == "light" else "#252D40"
# Rock tones: the nearest ridge is the darkest, the farthest ridge fades toward the sky
ROCK_NEAR = "#1B1B18" if THEME == "light" else "#070706"
ROCK_FAR = "#9AA0AE" if THEME == "light" else "#8A96C0"
ROCK_TEXT = "#F0EFE8"  # small print on the nearest rock, dark in both themes

# Constants
ANCHOR = "Matterhorn"  # the summit the panorama emphasizes
START_BEARING, BEARING_STEP = 116.25, 0.5  # bearing of the first value of every ridge line, and the step
POINTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # compass points, one every 45° of bearing

# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: bearing_deg
VIEW_ANGLE = "View angle (°)"  # role: view_angle_deg
RIDGE = "Ridge"  # role: ridge
PEAK = "Peak"  # role: peak
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own skyline table, for example df = pd.read_csv("panorama.csv")
# One row per bearing and ridge; PEAK and ELEVATION stand on the skyline (the farthest ridge) only, empty elsewhere.
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Each line holds viewing angles in hundredths of a degree (762 means 7.62)
ridge_lines = {
    1: [
        "-37 -38 -41 -38 -26 2 89 126 150 147 68 14 -1 -2 -3 -13 -32 -61 -68 -71 -73 -68 -63 -59 -54 -47 -43 -42 -37 -33 -24 -23 -24 -33 -39 -44 -53 -63 -69 -62 -45 -31 -34 -51",
        "-67 -78 -77 -76 -84 -84 -95 -116 -125 -127 -128 -135 -143 -151 -157 -160 -157 -155 -158 -167 -166 -169 -174 -171 -169 -164 -160 -160 -161 -159 -159 -162 -170 -176 -185",
        "-190 -200 -201 -201 -204 -199 -196 -198 -204 -197 -183 -167 -158 -142 -134 -132 -126 -117 -100 -80 -10 83 109 151 210 234 243 240 235 232 225 222 229 241 250 258 266 274",
        "280 284 286 291 323 360 361 355 370 389 411 432 428 405 373 346 323 316 321 329 347 350 349 343 329 299 262 231 221 216 222 230 235 235 238 238 236 259 346 408 421 431",
        "431 427 419 408 383 352 324 312 302 291 278 263 255 245 234 219 207 195 184 174 163 154 147 144 135 125 125 134 131 137 181 232 290 308 296 260 231 200 180 145 114 86 51",
        "5 -14 -25 -45 -68 -90 -125 -161 -205 -235 -250 -262 -279 -298 -318 -344 -359 -373 -383 -389 -395 -399 -403 -408 -408 -414 -427 -442 -443 -422 -388 -355 -349 -395 -394",
        "-382 -377 -377 -393 -417 -427 -428 -430 -432 -433 -442 -442 -440 -438 -441 -444 -455 -459 -445 -428 -402 -374 -327 -288 -260 -253 -260 -265 -257 -254 -262 -269 -276 -287",
        "-300 -311 -322 -329 -342 -354 -372 -395 -418 -429 -437 -448 -462 -480 -508 -517 -529 -534 -545 -551 -554 -560 -565 -567 -585 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
    ],
    2: [
        "762 771 779 784 790 807 832 850 862 872 876 876 826 748 699 692 702 711 719 730 736 740 742 741 736 752 761 772 782 788 793 795 793 765 703 676 641 631 631 628 623 605",
        "592 563 514 475 462 450 427 424 421 416 413 406 398 387 386 386 383 388 392 394 398 428 464 493 526 599 687 746 800 843 901 952 1003 1049 1081 1085 1084 1080 1076 1071",
        "1053 1019 982 947 918 889 881 875 867 861 836 818 812 805 798 796 790 778 765 752 743 734 722 707 689 688 691 696 711 748 773 791 827 865 885 875 850 808 778 739 714 754",
        "821 861 873 874 863 833 802 783 756 687 652 620 603 617 719 756 843 889 931 923 906 910 911 911 926 936 969 1008 988 999 1028 1038 1052 1066 1053 1021 999 989 961 949 941",
        "939 936 944 964 994 1022 1030 1046 1054 1054 1057 1056 1049 1048 1034 1027 1012 996 991 997 1001 1010 1021 1037 1049 1050 1041 1026 1010 987 944 869 808 735 689 651 586",
        "563 560 567 577 585 620 634 625 585 541 531 536 535 521 505 484 462 415 345 303 261 212 159 117 113 108 101 97 93 89 85 82 80 77 96 133 181 206 219 242 258 257 237 205",
        "177 166 158 153 148 157 182 194 183 157 134 119 101 70 49 38 35 23 7 -5 -11 -19 -29 -39 -49 -56 -63 -72 -81 -93 -106 -122 -135 -146 -154 -163 -172 -183 -190 -196 -203",
        "-195 -196 -209 -218 -218 -214 -213 -214 -217 -232 -244 -252 -252 -251 -252 -264 -275 -288 -318 -323 -324 -352 -364 -325 -308 -299 -301 -313 -293 -246 -209 -209 -212 -209",
        "-234 -260 -285 -323 -358 -403 -439 -461 -481 -497 -523 -550 -570 -582 -588 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595 -595 -595 -595 -595 -548 -491 -446 -411 -391 -370 -360 -345 -320 -313 -305 -288 -270 -267 -265 -262 -261 -263 -273 -279 -277 -279 -283 -299 -336 -368",
        "-398 -424 -433 -440 -468 -513 -537 -554 -579 -595 -595 -595 -595 -595 -595 -595 -579 -549 -520 -491 -447 -415 -387 -357 -323 -282 -258 -254 -253 -250 -246 -246 -261 -311",
        "-351 -388 -419 -429 -451 -464 -485 -513 -558 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595 -595",
        "-595 -595 -595 -595",
    ],
    3: [
        "762 771 779 784 790 809 851 871 895 906 916 927 937 956 972 992 1027 1028 1013 998 982 970 965 967 1007 1031 1024 992 970 955 924 901 896 896 850 817 804 768 728 699 688",
        "696 718 724 719 695 685 697 702 703 695 673 658 681 681 704 749 789 809 819 824 839 851 875 909 948 999 1011 1007 978 995 1007 1020 1030 1037 1056 1081 1085 1084 1080",
        "1076 1071 1053 1019 982 947 918 889 881 875 867 861 836 818 812 805 798 796 790 778 765 755 748 741 730 721 715 717 739 772 805 813 835 841 845 865 885 875 850 810 780",
        "739 714 754 821 861 873 874 863 833 802 783 756 687 652 620 603 617 719 756 843 889 931 923 906 910 911 911 926 936 969 1008 988 999 1028 1038 1052 1066 1053 1021 999 989",
        "961 949 941 939 936 944 964 994 1022 1030 1046 1054 1054 1057 1056 1049 1048 1034 1027 1012 996 991 997 1001 1010 1021 1037 1049 1050 1041 1026 1010 987 944 869 808 735",
        "689 651 586 563 560 567 577 585 620 634 625 585 541 531 536 535 521 505 484 462 415 345 303 261 238 238 225 200 191 182 176 170 162 153 132 142 157 171 186 198 206 219",
        "242 266 257 237 205 184 179 173 168 177 193 209 226 241 247 233 219 199 191 183 162 158 164 183 213 227 232 217 201 187 184 175 159 151 146 125 123 127 133 122 106 98 93",
        "89 91 103 131 130 116 119 131 141 227 333 380 424 509 516 535 543 546 467 402 334 252 183 119 94 76 66 49 25 -2 -46 -65 -91 -133 -145 -171 -209 -234 -260 -285 -323 -358",
        "-395 -426 -454 -476 -496 -510 -524 -540 -544 -548 -548 -547 -542 -540 -521 -500 -487 -472 -445 -419 -386 -368 -347 -330 -306 -282 -245 -204 -165 -125 -91 -52 -14 19 26 41",
        "52 67 93 94 101 90 144 197 242 254 251 219 180 153 153 166 167 104 70 10 -18 -11 -10 5 38 54 66 6 -27 -27 -33 -32 -33 -61 -80 -82 -93 -97 -79 -72 -71 -72 -55 -33 -28 -23",
        "-7 9 21 24 30 39 43 55 63 66 75 96 116 136 160 159 152 135 77 64 47 46 19 23 49 76 107 125 127 110 90 99 130 159 169 149 115 79 19 -32 -72 -114 -110 -112 -125 -167 -175",
        "-170 -176 -202 -240 -280 -319",
    ],
    4: [
        "762 771 779 784 790 809 851 871 895 906 916 927 937 956 972 992 1027 1028 1013 998 982 970 965 967 1007 1031 1024 992 970 955 924 901 896 896 850 817 804 768 734 749 755",
        "751 747 739 719 695 685 697 713 703 695 695 661 681 681 704 749 789 809 819 824 839 851 875 909 948 999 1011 1007 978 995 1007 1020 1030 1037 1056 1081 1085 1084 1080",
        "1076 1071 1053 1019 982 947 918 889 881 875 867 861 836 818 812 805 798 796 790 778 765 755 748 741 730 721 715 717 739 772 805 813 835 841 845 865 885 875 850 810 780",
        "739 714 754 821 861 873 874 863 833 802 783 756 687 652 620 603 617 719 756 843 889 931 923 906 910 911 911 926 936 969 1008 988 999 1028 1038 1052 1066 1053 1021 999 989",
        "961 949 941 939 936 944 964 994 1022 1030 1046 1054 1054 1057 1056 1049 1048 1034 1027 1012 996 991 997 1001 1010 1021 1037 1049 1050 1041 1026 1010 987 944 869 808 735",
        "689 651 586 563 560 567 577 585 620 634 625 585 541 531 536 535 521 505 484 462 415 345 303 261 238 238 225 200 191 182 176 170 162 153 132 142 157 171 186 198 206 219",
        "242 266 257 237 205 184 179 173 168 177 193 209 226 241 247 233 219 199 191 183 162 158 164 183 213 227 232 217 201 187 191 221 220 234 266 253 253 271 265 261 269 283",
        "289 295 295 277 270 271 270 281 326 358 469 529 589 605 724 770 763 709 642 568 426 409 369 334 303 272 235 199 198 181 175 171 161 151 147 139 131 130 126 145 161 174",
        "171 154 137 132 136 142 153 159 158 157 151 191 220 221 221 224 229 253 281 299 299 301 323 342 376 408 436 460 469 449 407 382 322 259 254 246 248 260 265 269 278 298",
        "296 245 239 253 329 369 404 448 480 471 420 388 378 376 365 384 409 410 377 338 301 272 246 220 264 295 291 265 272 284 298 324 336 343 344 352 354 372 398 424 465 504",
        "518 487 435 412 395 380 355 362 374 369 332 302 307 318 326 309 286 279 299 333 365 364 347 316 281 260 263 293 336 366 393 425 478 526 545 515 465 439 406 377 353 337",
        "316 293 285 242 200 160 144 153 173 187",
    ],
}
summit_lines = [
    "Dufourspitze; 128.75; 4633",
    "Liskamm; 149.75; 4532",
    "Castor; 174.25; 4223",
    "Pollux; 179.75; 4087",
    "Breithorn; 211.25; 4160",
    "Klein Matterhorn; 220.25; 3883",
    "Matterhorn; 265.25; 4478",
    "Dent Blanche; 292.75; 4357",
    "Ober Gabelhorn; 303.75; 4063",
    "Zinalrothorn; 320.75; 4221",
    "Weisshorn; 337.75; 4505",
]
frames = []
for ridge_no, text_lines in ridge_lines.items():
    angles = np.array(" ".join(text_lines).split(), dtype=float) / 100
    bearings = START_BEARING + BEARING_STEP * np.arange(len(angles))
    frames.append(pd.DataFrame({BEARING: bearings, VIEW_ANGLE: angles, RIDGE: ridge_no}))
df = pd.concat(frames, ignore_index=True)
summit_rows = [line.split(";") for line in summit_lines]
summit_at = {float(bearing): (name.strip(), float(height)) for name, bearing, height in summit_rows}
skyline_ridge = df[RIDGE].max()
df[PEAK] = df[BEARING].map(lambda b: summit_at.get(b, (None, np.nan))[0]).where(df[RIDGE] == skyline_ridge)
df[ELEVATION] = np.where(
    df[RIDGE] == skyline_ridge, df[BEARING].map(lambda b: summit_at.get(b, ("", np.nan))[1]), np.nan
)

# Plot: reads only df and the constants above
on_skyline = df[RIDGE] == df[RIDGE].max()
ridges = sorted(df[RIDGE].dropna().unique())  # nearest first
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_min = df[VIEW_ANGLE].min()  # lower edge of the plot: every layer is filled down to it
skyline_top = df[VIEW_ANGLE].max()
y_max = skyline_top * 1.65  # headroom for the staggered labels
summits = df.dropna(subset=[PEAK]).sort_values(BEARING)

rock = LinearSegmentedColormap.from_list("rock", [ROCK_NEAR, ROCK_FAR])
rock_tone = {r: rock(i / max(len(ridges) - 1, 1)) for i, r in enumerate(ridges)}

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.11)

# Sky gradient behind all layers: page color at the base, dusk tone at the top
sky_cmap = LinearSegmentedColormap.from_list("sky", [PAGE_BG, SKY_TOP])
ax.imshow(
    np.linspace(0, 1, 256).reshape(-1, 1),
    extent=(x_min, x_max, y_min, y_max),
    aspect="auto",
    cmap=sky_cmap,
    origin="lower",
    zorder=1,
    interpolation="bilinear",
)

# Ridge layers from far to near, each filled down to the lower edge
for order, ridge_no in enumerate(reversed(ridges)):
    layer = df[df[RIDGE] == ridge_no]
    ax.fill_between(layer[BEARING], y_min, layer[VIEW_ANGLE], color=rock_tone[ridge_no], linewidth=0, zorder=2 + order)
sky = df[on_skyline]
ax.plot(sky[BEARING], sky[VIEW_ANGLE], color=BRAND, linewidth=0.8, alpha=0.8, zorder=2.5)

# Axes, title and chrome (set before the labels are measured, so the layout is final)
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)
ax.yaxis.set_visible(False)
for side in ("left", "right", "top"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)
first_tick = np.ceil(x_min / 45) * 45
ticks = np.arange(first_tick, x_max, 45)
ax.set_xticks(ticks, [f"{POINTS[int(t // 45) % 8]} {t % 360:.0f}°" for t in ticks])
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlabel(BEARING, fontsize=10, color=INK)

title = "Matterhorn and Monte Rosa from Gornergrat · area-mountain-panorama · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=8)

# Source of the heights, small print on the nearest rock in the lower left corner
ax.text(
    x_min + 0.5 * (x_max - x_min) / 100,
    y_min + 1.5 * (y_max - y_min) / 100,
    "Heights: © swisstopo",
    fontsize=7,
    color=ROCK_TEXT,
    ha="left",
    va="bottom",
    zorder=20,
)

# Labels: each summit takes the lowest level at which its label meets no other label, no leader line
# and no ridge; levels are measured on the rendered text, so labels stagger where summits are close.
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()
unit_x, unit_y = (x_max - x_min) / 100, (y_max - y_min) / 100  # one percent of each axis
gap_x, gap_y = 0.17 * unit_x, 0.6 * unit_y  # clearance around a label
placed = []  # (centre, bottom, half width, height) of every label already set
leaders = []  # (bearing, summit angle, label bottom) of every leader line already set
for name, pos, elev, top in summits[[PEAK, BEARING, ELEVATION, VIEW_ANGLE]].itertuples(index=False):
    anchor = name == ANCHOR
    text = ax.text(
        pos,
        y_max,
        f"{name}\n{elev:.0f} m",
        ha="center",
        va="bottom",
        fontsize=10 if anchor else 8,
        fontweight="bold" if anchor else "regular",
        color=INK if anchor else INK_SOFT,
        linespacing=1.3,
        zorder=30,
    )
    box = text.get_window_extent(renderer).transformed(to_data)
    half_w, height = box.width / 2 + gap_x, box.height + 2 * gap_y
    later = summits.loc[summits[BEARING] > pos, [BEARING, VIEW_ANGLE]].to_numpy()  # leaders still to come
    boxes, lines = np.array(placed).reshape(-1, 4), np.array(leaders).reshape(-1, 3)
    options = []  # (bottom, shift size, centre): the lowest level for each sideways shift
    for shift in (0.0, -0.8, 0.8):
        centre = min(max(pos + shift * half_w, x_min + half_w + 0.13 * unit_x), x_max - half_w - 0.13 * unit_x)
        under = df.loc[df[BEARING].between(centre - half_w, centre + half_w) & on_skyline, VIEW_ANGLE].max()
        bottom = max(top, under) + 4 * unit_y
        coming = later[np.abs(later[:, 0] - centre) < half_w, 1]
        while bottom + height < y_max:
            label_hits = (
                (np.abs(centre - boxes[:, 0]) < half_w + boxes[:, 2])
                & (bottom < boxes[:, 1] + boxes[:, 3])
                & (boxes[:, 1] < bottom + height)
            ).any()
            leader_hits = (
                (np.abs(lines[:, 0] - centre) < half_w) & (bottom < lines[:, 2]) & (lines[:, 1] < bottom + height)
            ).any() or (
                (np.abs(pos - boxes[:, 0]) < boxes[:, 2]) & (boxes[:, 1] < bottom) & (top < boxes[:, 1] + boxes[:, 3])
            ).any()
            if not (label_hits or leader_hits or (coming < bottom).any()):
                break
            bottom += unit_y
        options.append((bottom, abs(shift), centre))
    bottom, _, centre = min(options)
    text.set_position((centre, bottom + gap_y))
    placed.append((centre, bottom, half_w, height))
    leaders.append((pos, top, bottom))
    ax.plot(
        [pos, pos],
        [top + 0.6 * unit_y, bottom + gap_y - 0.2 * unit_y],
        color=INK if anchor else INK_SOFT,
        linewidth=1.1 if anchor else 0.7,
        alpha=0.85 if anchor else 0.6,
        zorder=25,
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
