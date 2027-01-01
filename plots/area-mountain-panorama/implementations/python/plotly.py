""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint colors the layers are computed from
BLUE = "#4467A3"  # Imprint palette position 3
CYAN = "#2ABCCD"  # Imprint palette position 6
ROCK_STOP = "#024582"  # Imprint ramp stop
ROCK_INK = "#1A1A17"  # the light-theme ink, the dark end of the rock


# Constants
def mix(a, b, t):
    """Hex color t of the way from a to b."""
    ca, cb = [[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb, strict=True))


FOCAL_PEAK = "Aletschhorn"  # the best-known summit of the view, set in bold
COMPASS = {270: "W", 315: "NW", 0: "N", 45: "NE"}  # bearings that read as compass points
TICK_STEP = 15  # degrees between bearing ticks
CHAR_PX = 5.6  # rough width of one label character in px, for the label stagger
LABEL_PX = 27  # rough height of a two-line label in px
PLOT_PX = (750, 365)  # rough size of the plot area in px, for the label stagger
SOURCE = "Heights: © swisstopo"

# Columns: set these to your table's column names
BEARING = "bearing_deg"  # role: bearing_deg
ANGLE = "view_angle_deg"  # role: view_angle_deg
RIDGE = "ridge"  # role: ridge
PEAK = "peak"  # role: peak
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# View from Eggishorn: bearing of the first value 272.125, step 0.25, angles in hundredths of a degree
FIRST_BEARING, BEARING_STEP = 272.125, 0.25
RIDGE_LINES = {
    1: [
        "272 291 308 325 340 355 376 391 407 424 437 436 431 418 433 447 452 449 444 432 419 405 391 389 404 423 440 455 464 466 450 426 400 372 355 328 308 282 257 228 196 167",
        "127 87 45 13 -2 -13 -15 -22 -29 -42 -62 -92 -104 -123 -140 -178 -201 -216 -230 -239 -250 -265 -281 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285",
        "-285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -272 -232 -209 -186 -162 -135 -115 -89 -68 -45 -29 -7",
        "26 70 114 152 186 209 224 240 256 276 300 322 336 360 378 397 405 417 437 447 474 478 492 499 505 511 523 534 534 518 505 473 453 442 431 409 388 369 347 317 295 277 251",
        "239 225 209 179 159 143 131 120 113 109 107 105 103 103 100 97 93 92 90 86 82 77 72 67 62 54 41 24 5 0 0 -2 8 13 9 -4 -13 -18 -24 -29 -34 -42 -39 -33 -18 -4 4 6 6 -5 -27",
        "-59 -96 -120 -141 -174 -208 -242 -272 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285",
        "-285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285",
        "-285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285",
        "-285 -285 -285 -281 -271 -254 -248 -236 -224 -215 -204 -191 -172 -154 -144 -137 -130 -126 -116 -92 -66 -40 -24 -11 2 15 28 38 49 70 91 111 128 146 168 192 218 238 258 283",
        "304 318 340 359 365 368 372 371 390 410 427 433 437 440 439 437 437 438 447 464 483 496 495 502 505 484 449 438 427 405 405 402 390 363 333 309 291 271 260 235 224 213",
        "202 198 194 190 172 164 151 143 135 128 120 111 110 99 85 81 68 57 52 40 27 19 7 5 7 -10 -23 -27 -37 -25 -21 -32 -47 -70 -91 -108 -134 -162 -175 -199 -233 -241 -250 -267",
        "-271 -277 -283 -285 -285 -285 -285 -285 -285 -285 -285 -285 -285",
    ],
    2: [
        "488 519 547 582 610 613 601 589 578 577 588 594 591 578 561 553 553 566 576 587 596 604 608 612 629 655 671 670 667 656 641 644 648 655 660 667 668 666 636 617 605 592",
        "587 571 569 574 585 599 601 569 538 524 523 523 524 529 528 527 530 529 532 531 516 510 508 515 517 525 541 551 567 566 560 552 558 559 561 560 553 540 528 539 558 565",
        "565 583 579 544 509 468 449 443 436 435 423 420 419 414 409 404 400 396 393 390 383 376 368 364 365 366 369 370 369 363 353 338 331 326 331 332 330 334 339 343 343 343",
        "340 360 378 397 405 417 437 447 474 478 492 499 505 511 523 534 534 518 505 509 531 551 565 583 607 618 621 619 618 623 626 635 648 647 650 649 666 668 649 623 595 568",
        "546 518 490 458 457 447 436 419 406 393 383 365 348 334 316 300 286 285 281 271 262 251 244 234 227 218 209 199 190 175 166 153 138 131 121 111 100 92 84 70 63 38 8 -32",
        "-60 -81 -99 -116 -134 -150 -153 -154 -155 -157 -158 -161 -164 -167 -168 -169 -169 -168 -167 -167 -167 -167 -167 -167 -168 -168 -169 -169 -170 -169 -170 -170 -172 -173",
        "-175 -176 -177 -178 -176 -175 -177 -177 -176 -177 -176 -176 -171 -156 -134 -112 -93 -72 -46 -30 -19 -5 13 36 56 74 88 90 76 54 49 53 60 66 72 78 87 114 143 162 168 168",
        "173 197 221 246 265 287 317 349 372 407 449 482 486 490 494 499 505 511 525 543 559 579 600 624 639 643 652 667 669 644 611 608 614 626 635 636 640 646 662 678 676 657",
        "634 624 633 656 678 679 676 679 686 688 694 700 704 704 694 670 638 627 637 642 643 656 682 701 724 750 776 793 794 795 813 815 814 807 796 782 768 766 749 735 745 743",
        "729 711 703 707 712 722 731 736 752 754 748 717 687 666 655 638 623 611 598 586 577 564 560 551 543 531 520 510 502 496 493 489 488 486 480 483 485 484 485 485 485 479",
        "474 474 456 428 406 373 344 308 279 267 251 239 229 210 224 227 215 201 195 177 180 180 163 152 147 131 120 112 105 128 135 139 132 115 105",
    ],
    3: [
        "488 519 547 582 610 613 601 589 578 577 588 594 591 578 561 553 553 566 576 587 596 604 608 612 629 655 671 670 667 656 641 644 648 655 660 667 668 666 636 617 605 592",
        "587 571 569 574 585 599 601 569 538 524 523 523 524 529 528 527 530 529 532 531 516 510 508 515 517 525 541 551 567 566 560 552 558 559 561 560 559 583 605 620 640 653",
        "677 693 700 714 724 737 758 780 812 830 838 825 799 781 767 760 755 753 753 755 756 755 739 726 704 687 673 660 648 636 627 619 612 606 600 594 589 581 574 565 557 549",
        "543 538 537 536 534 535 531 533 524 512 507 499 505 511 523 534 534 518 508 509 531 551 565 583 607 618 621 619 618 623 626 635 648 647 650 649 666 668 649 623 595 568",
        "546 518 490 458 457 447 436 419 406 393 383 365 348 334 316 300 286 285 286 302 308 308 314 320 327 310 290 276 242 241 238 238 239 229 207 185 170 159 133 108 91 83 71",
        "59 48 44 25 -13 -14 -15 -16 -16 -17 -18 -18 -18 -18 -19 -20 -21 -23 -25 -21 -2 32 45 49 53 55 61 68 72 75 75 77 80 85 88 89 89 90 98 122 143 167 197 218 224 230 226 211",
        "199 183 175 168 164 157 147 148 165 177 196 211 213 206 211 221 227 227 232 233 238 241 247 251 261 277 283 284 283 274 285 297 303 312 325 333 351 372 407 449 482 486",
        "490 494 499 505 511 525 543 559 579 600 624 639 643 652 667 669 644 611 608 614 626 635 636 640 646 662 678 676 657 634 624 633 656 678 679 676 679 686 688 694 700 704",
        "704 694 670 638 627 637 642 643 656 682 701 724 750 776 793 794 795 813 815 814 807 796 782 768 766 749 735 745 743 729 711 703 707 712 722 731 736 752 754 748 717 687",
        "666 655 638 623 611 598 586 577 564 578 604 616 620 616 602 583 558 528 500 488 486 480 483 485 484 485 485 485 479 474 474 456 428 406 373 344 318 340 345 350 340 337",
        "325 331 333 334 326 311 302 296 286 272 255 258 288 299 316 327 328 321 295 272 249 224",
    ],
    4: [
        "488 519 547 582 610 613 601 589 578 577 588 594 591 578 561 553 553 566 576 587 596 604 608 612 629 655 671 670 667 656 641 644 648 655 660 667 668 666 636 617 605 592",
        "587 571 569 574 585 599 601 569 538 524 523 523 524 529 528 527 530 529 532 531 516 510 508 515 517 525 541 551 567 566 560 552 558 559 561 560 559 583 605 620 640 653",
        "677 693 700 714 724 737 758 780 812 830 838 825 799 781 767 760 755 753 753 755 756 755 739 726 704 687 673 660 648 636 627 619 612 606 600 594 589 581 574 565 557 549",
        "543 538 537 536 534 535 531 533 524 512 507 499 505 511 523 534 534 518 508 509 531 551 565 583 607 618 621 619 618 623 626 635 648 647 650 649 666 668 649 623 595 568",
        "546 518 490 458 457 447 436 419 406 393 383 365 348 351 368 392 412 428 446 448 433 414 418 417 410 388 382 382 382 376 351 333 323 314 310 286 269 259 243 228 221 226",
        "223 209 199 197 198 208 220 228 230 226 214 214 212 210 224 230 231 246 258 283 297 312 335 358 371 386 396 404 412 416 411 402 396 375 352 350 373 394 397 398 394 375",
        "352 329 309 289 290 314 329 331 327 325 319 311 299 285 259 237 232 222 226 231 237 244 250 250 248 253 275 287 287 283 280 277 277 283 284 283 281 285 297 303 312 325",
        "333 351 372 407 449 482 486 490 494 499 505 511 525 543 559 579 600 624 639 643 652 667 669 644 611 608 614 626 635 636 640 646 662 678 676 657 634 624 633 656 678 679",
        "676 679 686 688 694 700 704 704 694 670 638 627 637 642 643 656 682 701 724 750 776 793 794 795 813 815 814 807 796 782 768 766 749 735 745 743 729 711 703 707 712 722",
        "731 736 752 754 748 717 687 666 655 638 623 611 598 586 577 565 589 610 630 632 620 602 583 558 528 500 488 486 480 483 485 484 485 485 485 479 474 474 456 428 406 373",
        "344 318 340 345 350 340 337 325 331 335 337 326 311 302 296 286 272 264 258 288 299 316 327 328 321 295 272 249 224",
    ],
}
SUMMIT_LINES = [
    "Geisshorn; 278.625; 3740",
    "Aletschhorn; 295.625; 4194",
    "Dreieckhorn; 312.625; 3811",
    "Jungfrau; 318.875; 4158",
    "Mönch; 331.875; 4106",
    "Eiger; 336.875; 3967",
    "Gross Wannenhorn; 362.125; 3906",
    "Finsteraarhorn; 371.375; 4274",
    "Studerhorn; 379.625; 3632",
]
summits = [[part.strip() for part in line.split(";")] for line in SUMMIT_LINES]
name_at = {float(bearing): name for name, bearing, _ in summits}
height_at = {float(bearing): float(height) for _, bearing, height in summits}
ridges = []
for ridge_no, lines in RIDGE_LINES.items():
    angles = np.array(" ".join(lines).split(), dtype=float) / 100
    ridge = pd.DataFrame({BEARING: FIRST_BEARING + BEARING_STEP * np.arange(len(angles)), ANGLE: angles})
    ridge[RIDGE] = ridge_no
    # peak and elevation_m stand on the farthest ridge, the skyline, only
    on_skyline = ridge_no == max(RIDGE_LINES)
    ridge[PEAK] = ridge[BEARING].map(name_at) if on_skyline else None
    ridge[ELEVATION] = ridge[BEARING].map(height_at) if on_skyline else np.nan
    ridges.append(ridge)
df = pd.concat(ridges, ignore_index=True)

# Plot: reads only df and the constants above
far = df[RIDGE].max()
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_min = df[ANGLE].min()
skyline = df[df[RIDGE] == far]
peaks = skyline[skyline[PEAK].notna()].reset_index(drop=True)

# Layer colors: the nearest rock is the Imprint ramp stop darkened toward the ink; the farther
# ridges fade from Imprint blue toward the page color, the sky from Imprint cyan
rock = mix(ROCK_STOP, ROCK_INK, 0.45)
layer_stops = [rock, mix(rock, BLUE, 0.55), BLUE, mix(BLUE, PAGE_BG, 0.45)]
ridge_nos = sorted(df[RIDGE].dropna().unique())
layer_color = {
    no: layer_stops[round(rank * (len(layer_stops) - 1) / max(len(ridge_nos) - 1, 1))]
    for rank, no in enumerate(ridge_nos)
}
sky_low = mix(CYAN, PAGE_BG, 0.55)
sky_high = mix(CYAN, PAGE_BG, 0.92)

# Label stagger: each label stands above the terrain it spans; tiers rise until no label touches
# another label or a leader line
px_x, px_y = PLOT_PX[0] / (x_max - x_min), PLOT_PX[1] / (skyline[ANGLE].max() * 1.7 - y_min)
label_h = LABEL_PX / px_y
placed = []
for _, peak in peaks.iterrows():
    half_w = max(len(peak[PEAK]) * CHAR_PX * (1.15 if peak[PEAK] == FOCAL_PEAK else 1.0), 30) / 2 / px_x
    centre = min(max(peak[BEARING], x_min + half_w + 0.8), x_max - half_w - 0.8)
    window = skyline[skyline[BEARING].between(centre - half_w, centre + half_w)]
    base = max(window[ANGLE].max(), peak[ANGLE]) + 0.3 * label_h
    for tier in range(len(peaks) + 1):
        bottom = base + tier * 1.2 * label_h
        clash = any(
            abs(centre - p["centre"]) < half_w + p["half_w"] + 1.5
            and bottom < p["bottom"] + 1.1 * label_h
            and p["bottom"] < bottom + 1.1 * label_h
            or (
                p["bottom"] <= bottom
                and abs(peak[BEARING] - p["centre"]) < p["half_w"] + 0.5
                and p["bottom"] + label_h > peak[ANGLE]
            )
            or (bottom <= p["bottom"] and abs(p["x"] - centre) < half_w + 0.5 and bottom + label_h > p["y"])
            for p in placed
        )
        if not clash:
            break
    placed.append({"x": peak[BEARING], "y": peak[ANGLE], "centre": centre, "half_w": half_w, "bottom": bottom})
peaks["centre"] = [p["centre"] for p in placed]
peaks["bottom"] = [p["bottom"] for p in placed]
y_top = max(peaks["bottom"].max() + 1.4 * label_h, y_min + 1.45 * (skyline[ANGLE].max() - y_min))

fig = go.Figure()

# Sky: a vertical gradient from the cyan haze at the horizon to the page color
sky_rows = np.linspace(y_min, y_top, 48)
fig.add_trace(
    go.Heatmap(
        x=[x_min, x_max],
        y=sky_rows,
        z=np.tile(((sky_rows - y_min) / (y_top - y_min))[:, None] ** 0.8, (1, 2)),
        colorscale=[[0, sky_low], [1, sky_high]],
        showscale=False,
        zsmooth="best",
        hoverinfo="skip",
    )
)

# Ridge lines as filled layers, far to near, each down to the lower edge of the plot
for ridge_no in reversed(ridge_nos):
    layer = df[df[RIDGE] == ridge_no]
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([[x_min], layer[BEARING], [x_max]]),
            y=np.concatenate([[y_min], layer[ANGLE], [y_min]]),
            mode="lines",
            line={"color": layer_color[ridge_no], "width": 0},
            fill="toself",
            fillcolor=layer_color[ridge_no],
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Leader lines from each summit up to its label
leader_x, leader_y = [], []
for _, peak in peaks.iterrows():
    leader_x += [peak[BEARING], peak[BEARING], None]
    leader_y += [peak[ANGLE] + 0.08, peak["bottom"] - 0.05, None]
fig.add_trace(
    go.Scatter(
        x=leader_x, y=leader_y, mode="lines", line={"color": INK_SOFT, "width": 0.8}, hoverinfo="skip", showlegend=False
    )
)

# Summit markers answer the hover with name and height
fig.add_trace(
    go.Scatter(
        x=peaks[BEARING],
        y=peaks[ANGLE],
        mode="markers",
        marker={"size": 5, "color": INK_SOFT, "line": {"width": 0}},
        customdata=np.stack([peaks[PEAK], peaks[ELEVATION]], axis=-1),
        hovertemplate="%{customdata[0]}<br>%{customdata[1]:,.0f} m<extra></extra>",
        showlegend=False,
    )
)

# Labels: name on top, height in meters below
annotations = []
for _, peak in peaks.iterrows():
    is_focal = peak[PEAK] == FOCAL_PEAK
    annotations.append(
        {
            "x": peak["centre"],
            "y": peak["bottom"],
            "text": (
                f"<span style='font-size:{11 if is_focal else 10}px;font-weight:{800 if is_focal else 500};"
                f"color:{INK}'>{peak[PEAK]}</span><br>"
                f"<span style='font-size:9px;color:{INK_SOFT}'>{peak[ELEVATION]:.0f} m</span>"
            ),
            "showarrow": False,
            "align": "center",
            "xanchor": "center",
            "yanchor": "bottom",
            "yshift": -1,
        }
    )
annotations.append(
    {
        "x": 0.006,
        "y": 0.012,
        "xref": "paper",
        "yref": "paper",
        "text": SOURCE,
        "showarrow": False,
        "xanchor": "left",
        "yanchor": "bottom",
        "font": {"size": 10, "color": "#F0EFE8"},
    }
)

# Bearing ticks: degrees past 360 read as 0 and up, compass points where one falls on a tick
tick_vals = np.arange(np.ceil(x_min / TICK_STEP) * TICK_STEP, x_max + 1e-9, TICK_STEP)
tick_text = [f"{COMPASS.get(int(v % 360), '')} {int(v % 360)}°".strip() for v in tick_vals]

fig.update_layout(
    autosize=False,
    title={
        "text": "Aletschhorn and the Bernese Alps from Eggishorn · area-mountain-panorama · python · plotly · anyplot.ai",
        "font": {"size": 15, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.965,
        "yanchor": "top",
    },
    annotations=annotations,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": "Bearing (° clockwise from north)", "font": {"size": 13, "color": INK}, "standoff": 6},
        "range": [x_min, x_max],
        "tickmode": "array",
        "tickvals": tick_vals,
        "ticktext": tick_text,
        "tickfont": {"size": 11, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "fixedrange": True,
    },
    yaxis={"range": [y_min, y_top], "visible": False, "showgrid": False, "zeroline": False, "fixedrange": True},
    margin={"l": 18, "r": 18, "t": 42, "b": 54},
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
