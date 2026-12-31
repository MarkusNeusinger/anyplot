"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
BRAND = "#009E73"  # Imprint palette position 1, the focal summit

# Sky and rock tones: a sky gradient behind dark rock whose layers fade toward the haze
SKY_TOP = "#8FC3D6" if THEME == "light" else "#101A22"
SKY_HORIZON = "#F2ECDD" if THEME == "light" else "#2F5A6C"
HAZE = "#B9D3DD" if THEME == "light" else "#7FA8B8"
ROCK_NEAR = "#0B2A4C"  # darkest rock tone of the nearest ridge, same in both themes
HAZE_MAX = 0.62  # share of haze mixed into the farthest ridge; the others step evenly down to 0
SOURCE_INK = "#F0EFE8"  # small print on the rock, light in both themes

# Constants
FOCAL_PEAK = "Aletschhorn"  # the best-known summit of the view, bold and green
CANVAS_W, CANVAS_H = 800, 450  # logical px of the 3200 x 1800 render
MARGIN = {"l": 24, "r": 24, "t": 44, "b": 62}
NAME_PX, FOCAL_PX, HEIGHT_PX = 11, 13, 10  # label font sizes in px
LABEL_PAD_PX = 6  # clear space around a label box
TICK_STEP = 20  # degrees between the bearing ticks


def mix(a, b, share):
    """Blend hex colour a toward hex colour b by share (0 keeps a, 1 gives b)."""
    ca, cb = (int(a[i : i + 2], 16) for i in (1, 3, 5)), (int(b[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(ca, cb, strict=True))


# Columns: set these to your table's column names
BEARING = "Bearing (°)"  # role: bearing_deg
VIEW_ANGLE = "Viewing angle (°)"  # role: view_angle_deg
RIDGE = "Ridge"  # role: ridge
PEAK = "Peak"  # role: peak
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Each ridge is a list of text lines; the values are viewing angles in hundredths of a degree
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
FIRST_BEARING, BEARING_STEP = 272.125, 0.25
SUMMITS = [  # name, bearing, height in m
    ("Geisshorn", 278.625, 3740),
    ("Aletschhorn", 295.625, 4194),
    ("Dreieckhorn", 312.625, 3811),
    ("Jungfrau", 318.875, 4158),
    ("Mönch", 331.875, 4106),
    ("Eiger", 336.875, 3967),
    ("Gross Wannenhorn", 362.125, 3906),
    ("Finsteraarhorn", 371.375, 4274),
    ("Studerhorn", 379.625, 3632),
]
named = {round((bearing - FIRST_BEARING) / BEARING_STEP): (name, height) for name, bearing, height in SUMMITS}
rows = []
for ridge, text_lines in RIDGE_LINES.items():
    angles = [int(v) / 100 for line in text_lines for v in line.split()]
    for i, angle in enumerate(angles):
        peak, height = named[i] if ridge == max(RIDGE_LINES) and i in named else (None, None)
        rows.append(
            {BEARING: FIRST_BEARING + i * BEARING_STEP, VIEW_ANGLE: angle, RIDGE: ridge, PEAK: peak, ELEVATION: height}
        )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ridges = sorted(df[RIDGE].dropna().unique(), reverse=True)  # far to near, so the near layers cover the far ones
x_min, x_max = df[BEARING].min(), df[BEARING].max()
y_min = df[VIEW_ANGLE].min()
skyline = df[df[RIDGE] == ridges[0]]
peaks = df[df[PEAK].notna()].reset_index(drop=True)

plot_w_px = CANVAS_W - MARGIN["l"] - MARGIN["r"]
plot_h_px = CANVAS_H - MARGIN["t"] - MARGIN["b"]
deg_per_px_x = (x_max - x_min) / plot_w_px


def label_font(name):
    return FOCAL_PX if name == FOCAL_PEAK else NAME_PX


# Label boxes in bearing x viewing-angle units; the vertical scale depends on the final top, so settle it in a few passes
y_top = skyline[VIEW_ANGLE].max() + 0.4 * (skyline[VIEW_ANGLE].max() - y_min)
for _ in range(5):
    deg_per_px_y = (y_top - y_min) / plot_h_px
    placed = []  # (x0, x1, y_bottom, y_top, summit_x, summit_y)
    for _, p in peaks.iterrows():
        font = label_font(p[PEAK])
        width_px = max(len(p[PEAK]) * font * 0.5, len(f"{p[ELEVATION]:.0f} m") * HEIGHT_PX * 0.6) + 2 * LABEL_PAD_PX
        half = width_px * deg_per_px_x / 2
        centre = min(max(p[BEARING], x_min + half + 10 * deg_per_px_x), x_max - half - 10 * deg_per_px_x)
        x0, x1 = centre - half, centre + half
        under = skyline[(skyline[BEARING] >= x0) & (skyline[BEARING] <= x1)][VIEW_ANGLE].max()
        label_px = font + HEIGHT_PX + 2 * LABEL_PAD_PX + 4
        height_deg = label_px * deg_per_px_y
        for tier in range(len(peaks) + 1):
            bottom = max(under, p[VIEW_ANGLE]) + (18 + tier * label_px * 0.5) * deg_per_px_y
            top = bottom + height_deg
            clash = False
            for ox0, ox1, ob, ot, osx, osy in placed:
                boxes_meet = x0 < ox1 and ox0 < x1 and bottom < ot and ob < top
                my_leader_hits = ox0 < p[BEARING] < ox1 and ob < bottom and osy < ot
                their_leader_hits = x0 < osx < x1 and bottom < ot and osy < top
                clash = clash or boxes_meet or my_leader_hits or their_leader_hits
            if not clash:
                break
        placed.append((x0, x1, bottom, top, p[BEARING], p[VIEW_ANGLE]))
    y_top = max([box[3] for box in placed] + [skyline[VIEW_ANGLE].max()]) + 8 * deg_per_px_y

fig = go.Figure()

# Sky gradient behind everything
sky_y = np.linspace(y_min, y_top, 90)
fig.add_trace(
    go.Heatmap(
        x=[x_min, x_max],
        y=sky_y,
        z=np.tile(np.linspace(0, 1, len(sky_y))[:, None], (1, 2)),
        colorscale=[[0, SKY_HORIZON], [1, SKY_TOP]],
        showscale=False,
        zsmooth="best",
        hoverinfo="skip",
    )
)

# Ridge layers, far to near, each filled down to the lower edge
haze_shares = dict(zip(ridges, np.linspace(HAZE_MAX, 0, len(ridges)), strict=True))
for ridge in ridges:
    layer = df[df[RIDGE] == ridge]
    colour = mix(ROCK_NEAR, HAZE, haze_shares[ridge])
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([[x_min], layer[BEARING], [x_max]]),
            y=np.concatenate([[y_min], layer[VIEW_ANGLE], [y_min]]),
            mode="lines",
            line={"color": colour, "width": 1},
            fill="toself",
            fillcolor=colour,
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Leader lines and labels
annotations = []
for (_, p), (x0, x1, bottom, _, summit_x, summit_y) in zip(peaks.iterrows(), placed, strict=True):
    name, height = p[PEAK], p[ELEVATION]
    is_focal = name == FOCAL_PEAK
    fig.add_trace(
        go.Scatter(
            x=[summit_x, summit_x],
            y=[summit_y, bottom],
            mode="lines",
            line={"color": INK_SOFT, "width": 1},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    shown = f"<b>{name}</b>" if is_focal else name
    annotations.append(
        {
            "x": (x0 + x1) / 2,
            "y": bottom,
            "text": f"<span style='font-size:{label_font(name)}px'>{shown}</span><br>"
            f"<span style='font-size:{HEIGHT_PX}px'>{height:.0f} m</span>",
            "font": {"color": INK},
            "showarrow": False,
            "align": "center",
            "xanchor": "center",
            "yanchor": "bottom",
        }
    )

# Summit dots carry the hover: name and height
fig.add_trace(
    go.Scatter(
        x=peaks[BEARING],
        y=peaks[VIEW_ANGLE],
        mode="markers",
        marker={
            "size": [10 if n == FOCAL_PEAK else 6 for n in peaks[PEAK]],
            "color": [BRAND if n == FOCAL_PEAK else INK_SOFT for n in peaks[PEAK]],
            "line": {"width": 0},
        },
        customdata=np.column_stack([peaks[PEAK], peaks[ELEVATION]]),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:,.0f} m<extra></extra>",
        showlegend=False,
    )
)

# Source in the lower left corner, on the rock
annotations.append(
    {
        "xref": "paper",
        "yref": "paper",
        "x": 0.008,
        "y": 0.02,
        "text": "Heights: © swisstopo",
        "font": {"size": 10, "color": SOURCE_INK},
        "showarrow": False,
        "xanchor": "left",
        "yanchor": "bottom",
    }
)

title = "Aletschhorn and the Bernese Alps from Eggishorn · area-mountain-panorama · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
first_tick = int(np.ceil(x_min / TICK_STEP) * TICK_STEP)
tick_values = list(range(first_tick, int(x_max) + 1, TICK_STEP))
tick_text = ["N" if v % 360 == 0 else f"{v % 360}°" for v in tick_values]

fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center", "y": 0.97},
    annotations=annotations,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "range": [x_min, x_max],
        "title": {"text": "Bearing (° clockwise from north)", "font": {"size": 13, "color": INK}},
        "tickmode": "array",
        "tickvals": tick_values,
        "ticktext": tick_text,
        "tickfont": {"size": 12, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "fixedrange": True,
    },
    yaxis={"range": [y_min, y_top], "visible": False, "showgrid": False, "zeroline": False, "fixedrange": True},
    margin=MARGIN,
)

fig.write_image(f"plot-{THEME}.png", width=CANVAS_W, height=CANVAS_H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
