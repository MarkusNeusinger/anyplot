#' anyplot.ai
#' chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-31

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
HALO        <- "#1A1A17"  # dark halo keeps the gamut outlines readable on the bright fill in both themes

# Imprint palette: all eight positions, one per gamut in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
LAYER_LOCUS  <- "locus"
LAYER_GAMUT  <- "gamut"
LAYER_WHITE  <- "white point"
LAYER_SAMPLE <- "sample"
LABEL_NM     <- c(380, seq(460, 620, by = 10), 700)       # dense in the middle, few at the crowded ends
FILL_STEPS   <- 450                                       # raster cells along the longer axis
LABEL_PAD    <- 0.07                                      # axis room outside 0, as a share of the axis length
LONG_NM      <- 610                                       # from here on the labels sit further out, clear of the red corners
CHAR_W       <- 0.0114                                   # label width per character, in chromaticity units
LABEL_H      <- 0.030                                    # label box height, in chromaticity units
CLEARANCE    <- 0.012                                     # free space kept between a name label and any outline
LABEL_GAPS   <- c(0.010, 0.030, 0.055, 0.085, 0.120)      # distances tried from the point; beyond the first, a leader line
LEGEND_ZONE  <- c(0.54, 0.68)                             # the legend's lower-left corner, as shares of the panel
LABEL_SIDES  <- data.frame(sx = c(0, 0, 1, -1, 1, -1, 1, -1),   # above, below, right, left, then the diagonals
                           sy = c(1, -1, 0, 0, 1, 1, -1, -1))

# xyY at fixed luminance -> normalised sRGB hex (D65, IEC 61966-2-1 matrix), negatives clipped
xy_to_srgb <- function(x, y) {
  X <- x / y
  Z <- (1 - x - y) / y
  lin <- pmax(cbind(3.2406 * X - 1.5372 - 0.4986 * Z,
                   -0.9689 * X + 1.8758 + 0.0415 * Z,
                    0.0557 * X - 0.2040 + 1.0570 * Z), 0)
  lin <- lin / apply(lin, 1, max)
  enc <- ifelse(lin <= 0.0031308, 12.92 * lin, 1.055 * lin^(1 / 2.4) - 0.055)
  rgb(enc[, 1], enc[, 2], enc[, 3])
}

# Even-odd ray casting: which points (px, py) lie inside the polygon (vx, vy)
inside_polygon <- function(px, py, vx, vy) {
  inside <- rep(FALSE, length(px))
  j <- length(vx)
  for (i in seq_along(vx)) {
    crosses <- ((vy[i] > py) != (vy[j] > py)) &
      (px < (vx[j] - vx[i]) * (py - vy[i]) / (vy[j] - vy[i]) + vx[i])
    inside <- xor(inside, crosses)
    j <- i
  }
  inside
}

# Shoelace area of a closed polygon
polygon_area <- function(x, y) abs(sum(x * c(y[-1], y[1]) - c(x[-1], x[1]) * y)) / 2

# Points sampled densely along the closed outline of a polygon
outline_points <- function(x, y, n = 80) {
  t <- seq(0, 1, length.out = n)
  x2 <- c(x[-1], x[1])
  y2 <- c(y[-1], y[1])
  data.frame(x = as.vector(outer(t, x2 - x) + rep(x, each = n)),
             y = as.vector(outer(t, y2 - y) + rep(y, each = n)))
}

# Columns: set these to your table's column names
LAYER      <- "Layer"            # role: layer
NAME       <- "Name"             # role: name
WAVELENGTH <- "Wavelength (nm)"  # role: wavelength_nm
CIE_X      <- "CIE x"            # role: x
CIE_Y      <- "CIE y"            # role: y

# Data: replace this block with your own table, for example df <- read.csv("chromaticities.csv", check.names = FALSE)
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus_nm <- seq(380, 700, by = 5)
locus_x <- c(0.1741, 0.1740, 0.1738, 0.1736, 0.1733, 0.1730, 0.1726, 0.1721, 0.1714, 0.1703, 0.1689, 0.1669, 0.1644,
             0.1611, 0.1566, 0.1510, 0.1440, 0.1355, 0.1241, 0.1096, 0.0913, 0.0687, 0.0454, 0.0235, 0.0082, 0.0039,
             0.0139, 0.0389, 0.0743, 0.1142, 0.1547, 0.1929, 0.2296, 0.2658, 0.3016, 0.3373, 0.3731, 0.4087, 0.4441,
             0.4788, 0.5125, 0.5448, 0.5752, 0.6029, 0.6270, 0.6482, 0.6658, 0.6801, 0.6915, 0.7006, 0.7079, 0.7140,
             0.7190, 0.7230, 0.7260, 0.7283, 0.7300, 0.7311, 0.7320, 0.7327, 0.7334, 0.7340, 0.7344, 0.7346, 0.7347)
locus_y <- c(0.0050, 0.0050, 0.0049, 0.0049, 0.0048, 0.0048, 0.0048, 0.0048, 0.0051, 0.0058, 0.0069, 0.0086, 0.0109,
             0.0138, 0.0177, 0.0227, 0.0297, 0.0399, 0.0578, 0.0868, 0.1327, 0.2007, 0.2950, 0.4127, 0.5384, 0.6548,
             0.7502, 0.8120, 0.8338, 0.8262, 0.8059, 0.7816, 0.7543, 0.7243, 0.6923, 0.6589, 0.6245, 0.5896, 0.5547,
             0.5202, 0.4866, 0.4544, 0.4242, 0.3965, 0.3725, 0.3514, 0.3340, 0.3197, 0.3083, 0.2993, 0.2920, 0.2859,
             0.2809, 0.2770, 0.2740, 0.2717, 0.2700, 0.2689, 0.2680, 0.2673, 0.2666, 0.2660, 0.2656, 0.2654, 0.2653)
df <- bind_rows(
  tibble::tibble(!!LAYER := "locus", !!NAME := "Spectral locus", !!WAVELENGTH := locus_nm,
                 !!CIE_X := locus_x, !!CIE_Y := locus_y),
  # Display primaries: IEC 61966-2-1 (sRGB) and ITU-R BT.2020 (Rec. 2020)
  tibble::tibble(!!LAYER := "gamut", !!NAME := rep(c("sRGB", "Rec. 2020"), each = 3), !!WAVELENGTH := NA_real_,
                 !!CIE_X := c(0.64, 0.30, 0.15, 0.708, 0.170, 0.131),
                 !!CIE_Y := c(0.33, 0.60, 0.06, 0.292, 0.797, 0.046)),
  tibble::tibble(!!LAYER := "white point", !!NAME := "D65", !!WAVELENGTH := NA_real_,
                 !!CIE_X := 0.3127, !!CIE_Y := 0.3290),
  # Invented chromaticities of building luminaires and signal LEDs
  tibble::tibble(!!LAYER := "sample",
                 !!NAME := c("Warm downlight", "Cyan pool light", "Amber stair light",
                             "Exit-sign green", "Facade blue accent", "Alarm beacon"),
                 !!WAVELENGTH := NA_real_,
                 !!CIE_X := c(0.4053, 0.2000, 0.5500, 0.2100, 0.1550, 0.5800),
                 !!CIE_Y := c(0.3907, 0.3000, 0.4300, 0.6700, 0.1400, 0.3000))
)

# Plot: reads only df and the constants above
locus <- df |>
  filter(.data[[LAYER]] == LAYER_LOCUS, !is.na(.data[[CIE_X]]), !is.na(.data[[CIE_Y]])) |>
  arrange(.data[[WAVELENGTH]])
gamuts  <- df |> filter(.data[[LAYER]] == LAYER_GAMUT, !is.na(.data[[CIE_X]]), !is.na(.data[[CIE_Y]]))
whites  <- df |> filter(.data[[LAYER]] == LAYER_WHITE)
samples <- df |> filter(.data[[LAYER]] == LAYER_SAMPLE)

x_top <- max(df[[CIE_X]], na.rm = TRUE) * 1.09
y_top <- max(df[[CIE_Y]], na.rm = TRUE) * 1.08
pad   <- max(x_top, y_top) * LABEL_PAD  # room below and left of 0 for the wavelength labels

# Colored fill: a raster of chromaticities inside the locus outline (closed by the line of purples)
step <- max(x_top, y_top) / FILL_STEPS
grid <- expand.grid(gx = seq(step / 2, x_top, by = step), gy = seq(step / 2, y_top, by = step))
grid <- grid[inside_polygon(grid$gx, grid$gy, locus[[CIE_X]], locus[[CIE_Y]]), ]
grid$colour <- xy_to_srgb(grid$gx, grid$gy)

# Gamut names carry the share of the locus area their triangle covers
locus_area <- polygon_area(locus[[CIE_X]], locus[[CIE_Y]])
gamut_names <- unique(gamuts[[NAME]])
coverage <- vapply(gamut_names, \(g) {
  tri <- gamuts[gamuts[[NAME]] == g, ]
  polygon_area(tri[[CIE_X]], tri[[CIE_Y]]) / locus_area
}, numeric(1))
gamut_labels <- sprintf("%s  %.1f %%", gamut_names, 100 * coverage)
gamuts[[NAME]] <- factor(gamuts[[NAME]], levels = gamut_names)

# Wavelength marks: short ticks pointing away from the middle of the horseshoe
centre_x <- mean(range(locus[[CIE_X]]))
centre_y <- mean(range(locus[[CIE_Y]]))
marks <- locus |>
  filter(.data[[WAVELENGTH]] %in% LABEL_NM) |>
  mutate(dx = .data[[CIE_X]] - centre_x, dy = .data[[CIE_Y]] - centre_y,
         len = sqrt(dx^2 + dy^2), ux = dx / len, uy = dy / len,
         tick_x = .data[[CIE_X]] + 0.014 * ux, tick_y = .data[[CIE_Y]] + 0.014 * uy,
         far = ifelse(.data[[WAVELENGTH]] >= LONG_NM, 0.016, 0),
         text_x = .data[[CIE_X]] + (0.034 + far) * ux, text_y = .data[[CIE_Y]] + (0.030 + far) * uy,
         text = ifelse(row_number() == 1, paste(.data[[WAVELENGTH]], "nm"), as.character(.data[[WAVELENGTH]])))

# Name labels: for each point take the nearest side and distance whose box stays clear of every outline,
# marker, wavelength label, the legend and the labels placed before it; a long name may wrap onto two lines.
# The points themselves stay at their data values
named <- bind_rows(samples, whites) |> mutate(label = .data[[NAME]], label_x = NA_real_, label_y = NA_real_,
                                              leader = FALSE)
obstacles <- bind_rows(
  outline_points(locus[[CIE_X]], locus[[CIE_Y]], n = 12),
  unname(lapply(split(gamuts, gamuts[[NAME]]), \(g) outline_points(g[[CIE_X]], g[[CIE_Y]]))),
  data.frame(x = named[[CIE_X]], y = named[[CIE_Y]])
)
span <- x_top + pad
boxes <- bind_rows(
  data.frame(x = marks$text_x, y = marks$text_y, w = nchar(marks$text) * CHAR_W + 0.01, h = rep(LABEL_H, nrow(marks))),
  data.frame(x = (x_top + LEGEND_ZONE[1] * span - pad) / 2, y = (y_top + LEGEND_ZONE[2] * (y_top + pad) - pad) / 2,
             w = (1 - LEGEND_ZONE[1]) * span, h = (1 - LEGEND_ZONE[2]) * (y_top + pad))
)
for (i in seq_len(nrow(named))) {
  px <- named[[CIE_X]][i]
  py <- named[[CIE_Y]][i]
  words <- strsplit(named$label[i], " ")[[1]]
  half <- ceiling(length(words) / 2)
  variants <- unique(c(named$label[i], paste(paste(words[seq_len(half)], collapse = " "),
                                             paste(words[-seq_len(half)], collapse = " "), sep = "\n")))
  others <- obstacles[!(obstacles$x == px & obstacles$y == py), ]
  best <- NULL
  best_hits <- Inf
  for (gap in LABEL_GAPS) {
    for (txt in variants) {
      lines <- strsplit(txt, "\n")[[1]]
      w <- max(nchar(lines)) * CHAR_W + 0.012
      h <- LABEL_H * (1 + 0.8 * (length(lines) - 1))
      for (k in seq_len(nrow(LABEL_SIDES))) {
        cx <- px + LABEL_SIDES$sx[k] * (w / 2 + gap)
        cy <- py + LABEL_SIDES$sy[k] * (h / 2 + gap)
        hits <- sum(abs(others$x - cx) < w / 2 + CLEARANCE & abs(others$y - cy) < h / 2 + CLEARANCE) +
          100 * sum(abs(boxes$x - cx) < (boxes$w + w) / 2 + CLEARANCE &
                      abs(boxes$y - cy) < (boxes$h + h) / 2 + CLEARANCE) +
          100 * (cx - w / 2 < -pad | cx + w / 2 > x_top | cy - h / 2 < -pad | cy + h / 2 > y_top)
        if (hits < best_hits) {
          best <- list(x = cx, y = cy, w = w, h = h, gap = gap, txt = txt)
          best_hits <- hits
        }
        if (hits == 0) break
      }
      if (best_hits == 0) break
    }
    if (best_hits == 0) break
  }
  boxes <- rbind(boxes, data.frame(x = best$x, y = best$y, w = best$w, h = best$h))
  named$label[i] <- best$txt
  named$label_x[i] <- best$x
  named$label_y[i] <- best$y
  named$leader[i] <- best$gap > LABEL_GAPS[1]
}
leaders <- named |> filter(leader)

p <- ggplot() +
  geom_raster(data = grid, aes(x = gx, y = gy, fill = colour), interpolate = TRUE) +
  scale_fill_identity() +
  geom_polygon(data = locus, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]]),
               fill = NA, colour = INK, linewidth = 0.55) +
  geom_segment(data = marks, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], xend = tick_x, yend = tick_y),
               colour = INK, linewidth = 0.45) +
  geom_text(data = marks, aes(x = text_x, y = text_y, label = text), colour = INK_SOFT, size = 2.6) +
  geom_polygon(data = gamuts, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], group = .data[[NAME]]),
               fill = NA, colour = HALO, linewidth = 1.9, linejoin = "round") +
  geom_polygon(data = gamuts, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], colour = .data[[NAME]],
                                  linetype = .data[[NAME]]),
               fill = NA, linewidth = 0.9, linejoin = "round") +
  scale_colour_manual(values = IMPRINT_PALETTE, labels = gamut_labels, name = "Gamut, share of locus area") +
  scale_linetype_manual(values = c("solid", "42", "12", "solid", "42", "12", "solid", "42"),
                        labels = gamut_labels, name = "Gamut, share of locus area") +
  geom_segment(data = leaders, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], xend = label_x, yend = label_y),
               colour = INK, linewidth = 0.35) +
  geom_point(data = samples, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], shape = "Sample (invented LED)"),
             size = 2.6, fill = "#FFFDF6", colour = HALO, stroke = 0.7) +
  geom_point(data = whites, aes(x = .data[[CIE_X]], y = .data[[CIE_Y]], shape = "White point"),
             size = 3.4, fill = "#FFFDF6", colour = HALO, stroke = 0.9) +
  scale_shape_manual(values = c("Sample (invented LED)" = 21, "White point" = 23), name = NULL) +
  geom_label(data = named, aes(x = label_x, y = label_y, label = label), size = 2.8, lineheight = 0.85, colour = INK, fill = alpha(ELEVATED_BG, 0.88),
             linewidth = 0, label.padding = unit(0.12, "lines"), label.r = unit(0.1, "lines")) +
  coord_equal(xlim = c(-pad, x_top), ylim = c(-pad, y_top), expand = FALSE) +
  scale_x_continuous(breaks = scales::breaks_pretty(n = 8)) +
  scale_y_continuous(breaks = scales::breaks_pretty(n = 9)) +
  guides(colour = guide_legend(order = 1, override.aes = list(linewidth = 1.1)),
         linetype = guide_legend(order = 1),
         shape = guide_legend(order = 2)) +
  labs(title = "chromaticity-cie1931-gamut · r · ggplot2 · anyplot.ai",
       subtitle = "Building luminaires against the sRGB and Rec. 2020 display gamuts",
       caption = "Spectral locus: NBS Monograph 104 (1968), Table 2(a), wavelengths in nm.\nFill approximate, clipped outside the sRGB triangle. Sample chromaticities are invented.",
       x = CIE_X, y = CIE_Y) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    panel.grid.major  = element_line(colour = alpha(INK, 0.12), linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.line         = element_line(colour = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(colour = INK, size = 10),
    axis.text         = element_text(colour = INK_SOFT, size = 8),
    plot.title        = element_text(colour = INK, size = 12, face = "bold"),
    plot.subtitle     = element_text(colour = INK_SOFT, size = 9),
    plot.caption      = element_text(colour = INK_MUTED, size = 6.5, hjust = 0),
    plot.caption.position = "plot",
    plot.title.position   = "plot",
    legend.position   = "inside",
    legend.position.inside = c(0.99, 0.99),
    legend.justification   = c(1, 1),
    legend.background = element_blank(),
    legend.box.background = element_rect(fill = ELEVATED_BG, colour = NA),
    legend.box.margin = margin(4, 6, 4, 6),
    legend.box.just   = "left",
    legend.margin     = margin(2, 2, 2, 2),
    legend.spacing.y  = unit(2, "pt"),
    legend.key.width  = unit(1.6, "lines"),
    legend.text       = element_text(colour = INK_SOFT, size = 8),
    legend.title      = element_text(colour = INK, size = 9),
    plot.margin       = margin(12, 14, 10, 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
