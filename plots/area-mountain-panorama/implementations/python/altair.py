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

# Dusk sky behind the rock (spec-authorized chrome), theme-adaptive
SKY_HORIZON = "#FFD9A8" if THEME == "light" else "#8A5A45"
SKY_MID = "#E4B9C6" if THEME == "light" else "#4A3358"
SKY_ZENITH = "#AEA8D6" if THEME == "light" else "#141A33"
# Rock tones: the nearest ridge is the darkest, the farthest one fades toward the sky
ROCK_NEAR = "#0B3B30" if THEME == "light" else "#06120F"
ROCK_FAR = "#8D8AB0" if THEME == "light" else "#5A6580"
ROCK_TEXT = "#F0EFE8"  # print on the nearest rock, dark in both themes


def mix(color_a, color_b, t):
    """Blend two hex colors; t = 0 gives color_a, t = 1 gives color_b."""
    a = np.array([int(color_a[i : i + 2], 16) for i in (1, 3, 5)])
    b = np.array([int(color_b[i : i + 2], 16) for i in (1, 3, 5)])
    return "#" + "".join(f"{int(round(v)):02X}" for v in a + (b - a) * t)


# Column constants
BEARING = "bearing_deg"  # role: bearing_deg
VIEW_ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m
FOCAL_PEAK = "Eiger"  # the best-known summit of the view, set in bold type

# Data
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Every number is a viewing angle in hundredths of a degree (444 means 4.44); ridge 1 is the nearest.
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
SUMMIT_LINES = [  # name; bearing in degrees; height in meters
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
for ridge_id, lines in RIDGE_LINES.items():
    angles = np.array(" ".join(lines).split(), dtype=float) / 100
    frame = pd.DataFrame({BEARING: FIRST_BEARING + BEARING_STEP * np.arange(len(angles)), VIEW_ANGLE: angles})
    frame[RIDGE] = ridge_id
    frames.append(frame)
df = pd.concat(frames, ignore_index=True)
summit_rows = [[part.strip() for part in line.split(";")] for line in SUMMIT_LINES]
names = {round(float(bearing), 2): name for name, bearing, _ in summit_rows}
heights = {round(float(bearing), 2): float(height) for _, bearing, height in summit_rows}
on_skyline = df[RIDGE] == df[RIDGE].max()
df[PEAK] = df[BEARING].round(2).map(names).where(on_skyline, None)
df[ELEVATION] = df[BEARING].round(2).map(heights).where(on_skyline, np.nan)
df = df[[BEARING, VIEW_ANGLE, RIDGE, PEAK, ELEVATION]]

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
BEARING_F, VIEW_F, PEAK_F, ELEVATION_F = (c.translate(ESCAPE) for c in (BEARING, VIEW_ANGLE, PEAK, ELEVATION))

peaks = df[df[PEAK].notna()].reset_index(drop=True)
peaks["height_text"] = peaks[ELEVATION].astype(int).astype(str) + " m"
peaks["name_size"] = np.where(peaks[PEAK] == FOCAL_PEAK, 17, 11)

x_lo, x_hi = df[BEARING].min(), df[BEARING].max()
floor_angle = df[VIEW_ANGLE].min()

# Label placement: tiers count up from above the highest skyline, and a label may sit centred over its
# summit or run to either side of the leader. A seeded search picks tier and side for every summit so that
# no text touches other text or the plot edge and no leader runs through a lower label.
PX_PER_DEG = 770 / (x_hi - x_lo)  # horizontal pixels of the 800 px wide chart per degree of bearing
text_px = np.maximum(
    peaks[PEAK].str.len() * 0.6 * peaks["name_size"], peaks["height_text"].str.len() * 0.55 * 10
).to_numpy()
half_width = text_px / PX_PER_DEG / 2 + 0.5
leader_x = peaks[BEARING].to_numpy()
n_peaks, max_tier = len(peaks), 5
rng = np.random.default_rng(7)


def label_centre(side):
    """Centre of each label for side -1 (runs left of its leader), 0 (centred) or +1 (runs right)."""
    return np.clip(leader_x + side * (half_width - 0.8), x_lo + half_width + 0.6, x_hi - half_width - 0.6)


def cost(tier, side):
    centre = label_centre(side)
    lo, hi = centre - half_width, centre + half_width
    overlap = (lo[:, None] < hi[None, :]) & (lo[None, :] < hi[:, None])
    same_tier = tier[:, None] == tier[None, :]
    through = (
        (tier[:, None] > tier[None, :])
        & (lo[None, :] - 0.4 < leader_x[:, None])
        & (leader_x[:, None] < hi[None, :] + 0.4)
    )
    return (
        10 * np.sum(np.triu(overlap & same_tier, 1))
        + 10 * np.sum(through)
        + 0.05 * tier.sum()
        + 0.02 * np.abs(side).sum()
    )


best_tier, best_side, best_cost = np.zeros(n_peaks, dtype=int), np.zeros(n_peaks, dtype=int), np.inf
for _ in range(40 if n_peaks else 0):
    tier, side = rng.integers(0, max_tier, n_peaks), rng.integers(-1, 2, n_peaks)
    current = cost(tier, side)
    for step in range(1500):
        k = rng.integers(n_peaks)
        trial_tier, trial_side = tier.copy(), side.copy()
        if rng.random() < 0.5:
            trial_tier[k] = rng.integers(0, max_tier)
        else:
            trial_side[k] = rng.integers(-1, 2)
        trial = cost(trial_tier, trial_side)
        if trial <= current or rng.random() < np.exp((current - trial) / (2.0 * (1 - step / 1500) + 0.05)):
            tier, side, current = trial_tier, trial_side, trial
        if current < best_cost:
            best_tier, best_side, best_cost = tier, side, current
tiers = best_tier
label_x = label_centre(best_side)
TIER_STEP = 3.1  # degrees of view angle per label tier: room for a name above its height
peaks["label_x"] = label_x
peaks["label_y"] = df[VIEW_ANGLE].max() + 1.0 + tiers * TIER_STEP

y_hi = peaks["label_y"].max() + TIER_STEP + 0.6 if len(peaks) else df[VIEW_ANGLE].max() * 1.3
X_SCALE = alt.Scale(domain=[x_lo, x_hi], nice=False)
Y_SCALE = alt.Scale(domain=[floor_angle, y_hi], nice=False)
X_TITLE = "Bearing from Männlichen (° clockwise from north)"
x_ticks = [int(v) for v in np.arange(np.ceil(x_lo / 20) * 20, x_hi + 1, 20)]
X_AXIS = alt.Axis(values=x_ticks, labelExpr="datum.value + '°'", grid=False, domainColor=INK_SOFT, tickColor=INK_SOFT)
y_enc = alt.Y(VIEW_F, type="quantitative", scale=Y_SCALE, axis=None)

tooltip = [
    alt.Tooltip(PEAK_F, type="nominal", title="Summit"),
    alt.Tooltip(ELEVATION_F, type="quantitative", title="Height (m)"),
]

# Layer 1: sky gradient from the zenith down to the horizon
sky_df = pd.DataFrame({"x_min": [x_lo], "x_max": [x_hi], "y_min": [floor_angle], "y_max": [y_hi]})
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
        x=alt.X("x_min:Q", scale=X_SCALE, axis=X_AXIS, title=X_TITLE),
        x2="x_max:Q",
        y=alt.Y("y_min:Q", scale=Y_SCALE, axis=None),
        y2="y_max:Q",
    )
)

# Layers 2..: one filled ridge per distance, drawn from the farthest to the nearest, each down to the lower edge
ridge_ids = df[RIDGE].drop_duplicates().sort_values(ascending=False).tolist()
ridge_layers = []
for rank, ridge_id in enumerate(ridge_ids):
    tone = mix(ROCK_NEAR, ROCK_FAR, (len(ridge_ids) - 1 - rank) / max(len(ridge_ids) - 1, 1))
    ridge_layers.append(
        alt.Chart(df[df[RIDGE] == ridge_id])
        .mark_area(color=tone, opacity=1.0, clip=True, line={"color": mix(tone, SKY_MID, 0.35), "strokeWidth": 1.0})
        .encode(
            x=alt.X(BEARING_F, type="quantitative", scale=X_SCALE, axis=X_AXIS, title=X_TITLE),
            y=y_enc,
            y2=alt.Y2(datum=floor_angle),
        )
    )

# Summit markers, leaders from each summit up to its label, labels (name above height)
markers = (
    alt.Chart(peaks)
    .mark_point(filled=True, size=36, color=INK, opacity=1.0)
    .encode(x=alt.X(BEARING_F, type="quantitative"), y=y_enc, tooltip=tooltip)
)
leaders = (
    alt.Chart(peaks)
    .mark_rule(strokeWidth=1.0, color=INK_SOFT)
    .encode(x=alt.X(BEARING_F, type="quantitative"), y=y_enc, y2="label_y:Q", tooltip=tooltip)
)
label_x_enc = alt.X("label_x:Q")
label_y_enc = alt.Y("label_y:Q")
focal = peaks[peaks[PEAK] == FOCAL_PEAK]
others = peaks[peaks[PEAK] != FOCAL_PEAK]
label_layers = []
for subset, weight, name_dy in ((others, "normal", -14), (focal, "bold", -15)):
    label_layers.append(
        alt.Chart(subset)
        .mark_text(fontWeight=weight, color=INK, dy=name_dy, baseline="bottom")
        .encode(
            x=label_x_enc,
            y=label_y_enc,
            text=alt.Text(PEAK_F, type="nominal"),
            size=alt.Size("name_size:Q", scale=None, legend=None),
            tooltip=tooltip,
        )
    )
label_layers.append(
    alt.Chart(peaks)
    .mark_text(fontSize=10, color=INK_SOFT, dy=-2, baseline="bottom")
    .encode(x=label_x_enc, y=label_y_enc, text="height_text:N", tooltip=tooltip)
)

# Source note inside the picture, lower right corner on the nearest rock
source = (
    alt.Chart(pd.DataFrame({"x": [x_hi], "y": [floor_angle]}))
    .mark_text(
        text="Heights: © swisstopo", fontSize=11, color=ROCK_TEXT, align="right", baseline="bottom", dx=-8, dy=-6
    )
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"))
)

title_str = "Eiger, Mönch and Jungfrau from Männlichen · area-mountain-panorama · python · altair · anyplot.ai"

chart = (
    alt.layer(sky, *ridge_layers, leaders, markers, *label_layers, source)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(title_str, fontSize=15, anchor="start", offset=10, color=INK),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridOpacity=0.0,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        tickSize=5,
    )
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
