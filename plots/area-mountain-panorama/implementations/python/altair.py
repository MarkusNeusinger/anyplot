"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import importlib
import os
import sys


# Drop script directory from sys.path so `altair` resolves the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
from PIL import Image


# Theme tokens — chrome flips with theme; Imprint palette data colors stay constant
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Dusk sky gradient behind the range and the rock tones, from the farthest ridge to the nearest one
SKY_ZENITH = "#A9A6CB" if THEME == "light" else "#0B0D18"
SKY_MID = "#E4BAC2" if THEME == "light" else "#2A1E36"
SKY_HORIZON = "#FFDDB4" if THEME == "light" else "#6A4630"
ROCK_FAR = "#9A94B6" if THEME == "light" else "#5E5878"
ROCK_NEAR = "#161B1D" if THEME == "light" else "#050708"
ROCK_TEXT = "#F0EFE8"  # small print on the nearest rock, dark in both themes

# Constants
COMPASS = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}
FOCAL_SUMMIT = "Eiger"  # the summit set in bold, larger type
SOURCE_NOTE = "Heights: © swisstopo"

# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: bearing_deg
VIEW_ANGLE = "View angle (°)"  # role: view_angle_deg
RIDGE = "Ridge"  # role: ridge
PEAK = "Summit"  # role: peak
ELEVATION = "Height (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
RIDGE_LINES = {
    1: [
        "-645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -643 -623 -598 -562 -534 -515 -502 -484 -466 -452 -447 -445 -431 -406 -373 -324 -275",
        "-252 -235 -212 -186 -143 -114 -70 -26 2 27 47 69 91 123 171 229 268 292 319 338 357 370 385 403 409 402 396 414 433 457 472 488 498 503 493 491 500 500 499 516 532 542",
        "551 558 566 582 591 607 623 638 649 658 661 664 683 697 708 717 727 744 753 757 770 775 785 795 809 824 839 867 877 893 918 948 986 1003 1025 1047 1058 1079 1097 1137",
        "1171 1187 1209 1228 1255 1270 1288 1299 1300 1307 1313 1319 1327 1328 1322 1304 1288 1270 1246 1219 1200 1178 1154 1130 1111 1093 1075 1056 1039 1028 1046 1050 1042 1031",
        "1044 1045 1038 1035 1034 1032 1029 1025 1026 1027 1027 1020 1021 1017 1025 1032 1045 1059 1071 1078 1087 1099 1114 1140 1173 1200 1222 1225 1220 1213 1209 1197 1180 1163",
        "1139 1114 1093 1072 1057 1039 1019 1007 970 936 912 882 830 789 755 723 696 676 633 613 598 573 555 539 511 471 432 452 454 440 428 417 437 487 539 565 607 645 648 650",
        "654 650 629 602 592 591 588 584 581 582 585 591 602 619 627 632 637 651 670 697 720 734 757 762 756 745 734 722 706 686 670 654 652 650 647 638 631 625 624 616 604 615",
        "636 646 643 639 642 645 647 637 630 631 632 637 637 618 589 562 538 522 500 464 439 425 427 437 434 420 409 396 380 330 305 284 263 242 237 256 272 269 257 248 238 230",
        "221 214 209 211 214 218 218 220 220 219 228 231 214 195 176 154 134 116 108 91 65 40 31 20 -16 -62 -111 -131 -145 -160 -165 -200 -221 -262 -355 -437 -538 -645 -645 -645",
        "-645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -645 -637 -622 -593 -568 -557 -549",
        "-536 -519 -507 -502 -493 -482 -468 -450 -432 -415 -400 -391 -377 -367 -355 -340 -331 -319 -303 -294 -281 -273 -274 -277 -277 -283 -298 -308 -315 -322 -309 -298 -285 -268",
        "-247 -227 -209 -196 -178 -165 -136 -117 -103 -83 -58 -30 -11 0 16 28 38 48 56 65 77 90 99 107 110 110 108 105 107 109 109 102 107 120 134 152 178 207",
    ],
    2: [
        "194 222 251 279 300 312 313 305 283 275 254 227 217 211 205 205 201 178 144 114 101 85 83 59 43 -7 -47 -98 -125 -137 -139 -141 -136 -141 -150 -90 -56 -24 10 31 59 79 109",
        "137 181 227 233 242 242 249 268 292 319 338 357 370 385 403 409 402 396 414 433 457 472 488 498 503 493 491 500 500 499 516 532 542 551 558 566 582 591 607 623 638 649",
        "658 661 664 683 697 708 717 727 744 753 757 770 775 785 795 809 824 839 867 877 893 918 948 986 1003 1025 1047 1058 1079 1097 1137 1171 1187 1209 1228 1255 1270 1288 1299",
        "1300 1307 1313 1319 1327 1328 1322 1304 1288 1270 1246 1219 1200 1178 1154 1130 1111 1093 1075 1056 1039 1028 1046 1050 1042 1031 1044 1045 1038 1035 1034 1032 1029 1025",
        "1026 1027 1027 1020 1021 1017 1025 1032 1045 1059 1071 1078 1087 1110 1139 1156 1177 1200 1222 1226 1224 1217 1209 1197 1184 1169 1152 1133 1120 1099 1070 1044 1019 1007",
        "970 936 913 882 864 841 822 817 818 798 774 766 769 772 773 773 785 792 796 792 789 786 773 761 760 761 762 760 764 774 800 808 817 811 803 813 820 839 860 871 891 898",
        "918 959 968 967 977 985 1004 1040 1044 1045 1045 1038 1049 1061 1084 1095 1096 1094 1103 1100 1086 1071 1060 1043 1022 995 971 956 947 935 916 902 895 874 869 868 851 868",
        "895 900 886 862 849 847 847 852 846 828 791 777 758 736 721 715 706 705 701 689 648 608 574 538 496 441 383 322 280 256 272 269 257 248 238 230 221 214 209 211 214 218",
        "218 220 220 219 228 231 214 195 176 154 134 116 108 91 65 40 31 20 -16 -62 -111 -131 -145 -160 -165 -200 -221 -262 -355 -437 -538 -548 -526 -486 -465 -445 -426 -407 -386",
        "-367 -325 -295 -269 -245 -225 -223 -225 -231 -243 -252 -259 -267 -275 -274 -261 -245 -238 -238 -241 -248 -258 -261 -261 -266 -274 -281 -289 -295 -299 -308 -320 -361 -402",
        "-398 -395 -386 -379 -370 -360 -353 -346 -339 -324 -305 -282 -260 -212 -194 -178 -157 -145 -136 -144 -144 -135 -131 -123 -117 -116 -113 -108 -98 -90 -78 -73 -72 -70 -66",
        "-65 -66 -62 -39 -19 -4 8 22 37 44 59 72 88 101 119 139 159 168 201 203 204 200 183 183 202 224 261 276 286 285 292 303",
    ],
    3: [
        "194 222 251 279 302 325 340 343 361 379 396 394 366 360 376 399 418 458 491 506 501 485 475 505 519 532 557 560 580 579 581 597 635 637 599 588 577 573 535 498 469 433",
        "396 365 351 341 329 316 314 312 305 300 319 338 357 370 385 403 409 402 396 414 433 457 472 488 498 503 493 491 500 500 499 516 532 542 551 558 566 582 591 607 623 638",
        "649 658 661 664 683 697 708 717 727 744 753 757 770 775 785 795 809 824 839 867 877 893 918 948 986 1003 1025 1047 1058 1079 1097 1137 1171 1187 1209 1228 1255 1270 1288",
        "1299 1300 1307 1313 1319 1327 1328 1322 1304 1288 1270 1246 1219 1200 1178 1154 1130 1111 1093 1075 1056 1039 1028 1046 1050 1042 1031 1044 1045 1038 1035 1034 1032 1029",
        "1025 1026 1027 1027 1020 1021 1017 1025 1032 1045 1059 1071 1078 1087 1110 1139 1156 1177 1200 1222 1226 1224 1217 1209 1197 1184 1169 1152 1133 1120 1099 1070 1044 1019",
        "1007 970 936 913 882 864 841 822 817 818 798 774 766 769 772 773 773 785 792 796 792 789 786 773 761 760 761 762 760 764 774 800 808 817 811 803 813 820 839 860 871 891",
        "898 918 959 968 967 977 985 1004 1040 1044 1045 1045 1038 1049 1061 1084 1095 1096 1094 1103 1100 1086 1071 1060 1043 1022 995 971 956 947 935 916 902 895 874 869 868 851",
        "868 895 900 886 862 849 847 847 852 846 828 791 777 758 736 721 715 706 705 701 689 648 635 634 623 640 655 656 641 627 616 622 626 621 610 600 584 570 538 510 475 451",
        "429 406 386 356 338 300 270 243 218 201 188 176 158 141 129 114 101 84 78 82 79 76 73 71 45 13 7 3 -4 -10 -17 -28 -43 -55 -59 -63 -61 -60 -58 -59 -55 -54 -51 -53 -43 -32",
        "-33 -47 -66 -89 -84 -74 -75 -55 -52 -45 -41 -34 -31 -11 7 28 54 84 118 164 185 211 243 259 279 298 306 319 323 327 328 327 326 317 320 328 347 353 364 364 353 331 323 313",
        "268 239 212 206 192 176 172 181 180 176 158 143 146 149 173 182 175 156 159 154 190 218 247 280 282 286 292 292 289 282 262 234 214 192 177 170 168 201 203 204 200 183",
        "183 202 224 261 276 286 285 292 303",
    ],
    4: [
        "444 441 425 414 404 404 399 375 361 379 396 394 366 360 376 399 418 458 491 506 501 485 475 505 519 532 557 560 580 579 581 597 635 672 692 680 658 622 619 619 624 632",
        "613 562 535 512 474 470 443 428 434 407 394 410 422 427 414 403 409 402 396 414 433 457 472 488 498 503 493 491 500 500 499 516 532 542 551 558 566 582 591 607 623 638",
        "649 658 661 664 683 697 708 717 727 744 753 757 770 775 785 795 809 824 839 867 877 893 918 948 986 1003 1025 1047 1058 1079 1097 1137 1171 1187 1209 1228 1255 1270 1288",
        "1299 1300 1307 1313 1319 1327 1328 1322 1304 1288 1270 1246 1219 1200 1178 1154 1130 1111 1093 1075 1056 1039 1028 1046 1050 1042 1031 1044 1045 1038 1035 1034 1032 1029",
        "1025 1026 1027 1027 1020 1021 1017 1025 1032 1045 1059 1071 1078 1087 1110 1139 1156 1177 1200 1222 1226 1224 1217 1209 1197 1184 1169 1152 1133 1120 1099 1070 1044 1019",
        "1007 970 936 913 882 864 841 822 817 818 798 774 766 769 772 773 773 785 792 796 792 789 786 773 761 760 761 762 760 764 774 800 808 817 811 803 813 820 839 860 871 891",
        "898 918 959 968 967 977 985 1004 1040 1044 1045 1045 1038 1049 1061 1084 1095 1096 1094 1103 1100 1086 1071 1060 1043 1022 995 971 956 947 935 916 902 895 874 869 868 851",
        "868 895 900 886 862 849 847 847 852 846 828 791 777 758 736 721 715 706 705 701 689 648 635 634 623 640 655 656 641 627 616 622 626 621 610 600 584 570 538 523 523 524",
        "518 508 503 487 515 534 536 537 529 517 506 507 490 477 467 453 417 383 361 360 358 357 360 372 377 369 392 401 392 390 409 425 455 477 494 499 493 485 476 451 425 401",
        "384 372 361 350 331 316 297 284 280 280 283 291 319 353 384 394 402 405 396 380 372 352 322 291 270 258 260 259 279 298 306 319 323 327 328 327 326 317 320 328 347 353",
        "364 365 388 384 372 360 346 328 310 321 330 360 390 419 420 406 377 343 340 325 335 345 357 376 385 401 407 397 389 400 395 372 374 383 379 356 342 323 308 314 303 295",
        "289 274 265 268 244 216 205 202 224 261 276 286 285 292 303",
    ],
}
SUMMIT_LINES = [
    "Schreckhorn; 102.35; 4078",
    "Eiger; 130.85; 3967",
    "Mönch; 145.25; 4106",
    "Jungfrau; 167.75; 4158",
    "Mittaghorn; 181.55; 3890",
    "Grosshorn; 188.15; 3754",
    "Breithorn; 196.55; 3780",
    "Gspaltenhorn; 215.45; 3436",
    "Blüemlisalphorn; 221.15; 3660",
]
FIRST_BEARING, BEARING_STEP = 92.15, 0.3
frames = []
for ridge_no, ridge_lines in RIDGE_LINES.items():
    angles_deg = np.array(" ".join(ridge_lines).split(), dtype=float) / 100
    bearings = (FIRST_BEARING + BEARING_STEP * np.arange(len(angles_deg))).round(2)
    frames.append(pd.DataFrame({BEARING: bearings, VIEW_ANGLE: angles_deg, RIDGE: ridge_no}))
df = pd.concat(frames, ignore_index=True)
summit_rows = [line.split(";") for line in SUMMIT_LINES]
summit_table = pd.DataFrame(
    {
        BEARING: [round(float(r[1]), 2) for r in summit_rows],
        RIDGE: max(RIDGE_LINES),
        PEAK: [r[0].strip() for r in summit_rows],
        ELEVATION: [float(r[2]) for r in summit_rows],
    }
)
df = df.merge(summit_table, on=[BEARING, RIDGE], how="left")  # names and heights stand on the skyline ridge only

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
BEARING_F, VIEW_ANGLE_F, PEAK_F, ELEVATION_F = (c.translate(ESCAPE) for c in (BEARING, VIEW_ANGLE, PEAK, ELEVATION))
peaks = df[df[PEAK].notna()].sort_values(BEARING).reset_index(drop=True)
skyline_top = df[VIEW_ANGLE].max()

# Coordinate system: the layers reach both side edges and the lower edge of the plot
x_lo, x_hi = df[BEARING].min(), df[BEARING].max()
y_lo = df[VIEW_ANGLE].min()
row_height = 0.13 * (skyline_top - y_lo)  # one label (name above height) in degrees of view angle
label_base = skyline_top + 0.4 * row_height

# Label placement: every label sits above the highest ridge in a tier, centred on its leader or running
# to one side of it. A leader never crosses a lower tier's label, and labels in a tier never touch.
deg_per_px = (x_hi - x_lo) / 680
focal = peaks[PEAK] == FOCAL_SUMMIT
name_px = np.where(focal, 15 * 0.72, 11 * 0.7)
label_w = np.maximum(peaks[PEAK].str.len() * name_px, 7 * 10 * 0.6) * deg_per_px + 1.6
pad_edge = 12 * deg_per_px
SPANS = {"center": (-0.5, 0.5), "left": (0.0, 1.0), "right": (-1.0, 0.0)}


def fits(i, tier, align, placed):
    start, end = (peaks[BEARING][i] + f * label_w[i] for f in SPANS[align])
    if start < x_lo + pad_edge or end > x_hi - pad_edge:
        return False
    x = peaks[BEARING][i]
    return not any(
        (t == tier and start < e and s < end) or (tier > t and s < x < e) or (tier < t and start < px < end)
        for t, s, e, px in placed
    )


def search(i, n_tiers, placed, choice):
    if i == len(peaks):
        return choice
    for tier in range(n_tiers):
        for align in SPANS:
            if fits(i, tier, align, placed):
                x, w = peaks[BEARING][i], label_w[i]
                span = (x + SPANS[align][0] * w, x + SPANS[align][1] * w, x)
                found = search(i + 1, n_tiers, [*placed, (tier, *span)], [*choice, (tier, align)])
                if found:
                    return found
    return None


# the fewest tiers that hold every label
choice = next(
    (c for c in (search(0, n, [], []) for n in range(1, 9)) if c), [(i % 4, "center") for i in range(len(peaks))]
)
tiers = [t for t, _ in choice]
aligns = [a for _, a in choice]
peaks["label_y"] = label_base + np.array(tiers) * row_height
peaks["label_align"] = aligns
peaks["elev_label"] = peaks[ELEVATION].astype(int).astype(str) + " m"
y_hi = label_base + (max(tiers, default=0) + 1.15) * row_height

X_SCALE = alt.Scale(domain=[x_lo, x_hi], nice=False)
X_TITLE = "Bearing (degrees clockwise from north)"
Y_SCALE = alt.Scale(domain=[y_lo, y_hi], nice=False)
tick_values = [int(t) for t in np.arange(np.ceil(x_lo / 15) * 15, x_hi, 15)]
tick_labels = {str(t): f"{COMPASS[t % 360]} {t}°" if t % 360 in COMPASS else f"{t}°" for t in tick_values}
label_map = ", ".join(f"'{k}': '{v}'" for k, v in tick_labels.items())
label_expr = f"{{{label_map}}}[datum.value] || datum.value + '°'"
X_AXIS = alt.Axis(values=tick_values, labelExpr=label_expr, grid=False, labelFontSize=11, titleFontSize=12)

tooltip = [
    alt.Tooltip(PEAK_F, type="nominal", title=PEAK),
    alt.Tooltip(ELEVATION_F, type="quantitative", title=ELEVATION, format=",.0f"),
]


# Rock tones: linear blend in RGB from the far ridge to the near one
def blend(far, near, t):
    a, b = (np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) for h in (far, near))
    return "#" + "".join(f"{round(v):02X}" for v in a + (b - a) * t)


# Layer 1: sky gradient, the only layer with the x axis; no vertical axis, no grid
sky_df = pd.DataFrame({"x_min": [x_lo], "x_max": [x_hi], "y_min": [y_lo], "y_max": [y_hi]})
sky = (
    alt.Chart(sky_df)
    .mark_rect(
        color={
            "x1": 0,
            "y1": 0,
            "x2": 0,
            "y2": 1,
            "gradient": "linear",
            "stops": [
                {"offset": 0.0, "color": SKY_ZENITH},
                {"offset": 0.55, "color": SKY_MID},
                {"offset": 1.0, "color": SKY_HORIZON},
            ],
        }
    )
    .encode(
        x=alt.X("x_min:Q", scale=X_SCALE, title=X_TITLE, axis=X_AXIS),
        x2="x_max:Q",
        y=alt.Y("y_min:Q", scale=Y_SCALE, axis=None),
        y2="y_max:Q",
    )
)

# Layers 2+: one filled ridge line per distance, drawn from the farthest (highest number) to the nearest
ridge_numbers = sorted(df[RIDGE].dropna().unique(), reverse=True)
ridge_layers = []
for k, ridge_no in enumerate(ridge_numbers):
    ridge_df = df[df[RIDGE] == ridge_no].assign(floor=y_lo)
    rock = blend(ROCK_FAR, ROCK_NEAR, k / max(len(ridge_numbers) - 1, 1))
    ridge_layers.append(
        alt.Chart(ridge_df)
        .mark_area(color=rock, opacity=1.0, clip=True)
        .encode(
            x=alt.X(BEARING_F, type="quantitative", scale=X_SCALE, axis=X_AXIS, title=X_TITLE),
            y=alt.Y(VIEW_ANGLE_F, type="quantitative", scale=Y_SCALE, axis=None),
            y2="floor:Q",
        )
    )

# Leaders, summit marks and labels
summit_x = alt.X(BEARING_F, type="quantitative", scale=X_SCALE, axis=X_AXIS, title=X_TITLE)
summit_y = alt.Y(VIEW_ANGLE_F, type="quantitative", scale=Y_SCALE, axis=None)
leaders = (
    alt.Chart(peaks)
    .mark_rule(strokeWidth=1.0, opacity=0.75, color=INK_SOFT)
    .encode(x=summit_x, y=summit_y, y2="label_y:Q")
)
summit_marks = (
    alt.Chart(peaks)
    .mark_point(filled=True, size=70, color=IMPRINT_PALETTE[0], stroke=INK, strokeWidth=1.2, opacity=1.0)
    .encode(x=summit_x, y=summit_y, tooltip=tooltip)
)
label_layers = []
for align, sign in (("left", 1), ("center", 0), ("right", -1)):
    for is_focal, name_size, elev_size, name_dy in ((False, 11, 10, -13), (True, 15, 11, -17)):
        subset = peaks[(peaks["label_align"] == align) & ((peaks[PEAK] == FOCAL_SUMMIT) == is_focal)]
        label_x = alt.X(BEARING_F, type="quantitative", scale=X_SCALE, axis=X_AXIS, title=X_TITLE)
        label_y = alt.Y("label_y:Q", scale=Y_SCALE, axis=None)
        label_layers.append(
            alt.Chart(subset)
            .mark_text(
                fontSize=name_size,
                fontWeight="bold" if is_focal else "normal",
                color=INK,
                dy=name_dy,
                align=align,
                baseline="bottom",
                dx=3 * sign,
            )
            .encode(x=label_x, y=label_y, text=alt.Text(PEAK_F, type="nominal"), tooltip=tooltip)
        )
        label_layers.append(
            alt.Chart(subset)
            .mark_text(fontSize=elev_size, color=INK_SOFT, dy=-1, align=align, baseline="bottom", dx=3 * sign)
            .encode(x=label_x, y=label_y, text="elev_label:N", tooltip=tooltip)
        )

# Source note inside the picture, in the lower right corner on the nearest rock
source_df = pd.DataFrame({"x": [x_hi], "y": [y_lo], "note": [SOURCE_NOTE]})
source = (
    alt.Chart(source_df)
    .mark_text(align="right", baseline="bottom", dx=-8, dy=-6, fontSize=11, color=ROCK_TEXT)
    .encode(
        x=alt.X("x:Q", scale=X_SCALE, axis=X_AXIS, title=X_TITLE),
        y=alt.Y("y:Q", scale=Y_SCALE, axis=None),
        text="note:N",
    )
)

title_str = "Eiger, Mönch and Jungfrau from Männlichen · area-mountain-panorama · python · altair · anyplot.ai"
title_fs = max(11, round(16 * min(1.0, 67 / len(title_str))))

chart = (
    alt.layer(sky, *ridge_layers, leaders, summit_marks, *label_layers, source)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(title_str, fontSize=title_fs, anchor="start", offset=12, color=INK),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, tickSize=5)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas guard (pad / scale, never crop) — a no-op on a chart that fits
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
