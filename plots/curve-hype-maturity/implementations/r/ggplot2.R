#' anyplot.ai
#' curve-hype-maturity: Technology Hype Curve with Maturity Phases
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 88/100 | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"  # the `muted` anchor
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp, marks stops of the render's theme
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Constants
YEAR_CLASSES <- c("Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years")
CLASS_SHAPES <- setNames(c(21, 22, 23, 24), YEAR_CLASSES)
CLASS_COLORS <- setNames(gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(c(0, 1/3, 2/3, 1)), YEAR_CLASSES)
PHASES       <- c("Trigger", "Peak", "Trough", "Recovery", "Plateau")
PHASE_LIMITS <- c(0.13, 0.28, 0.48, 0.75)  # limits between the five phases on the 0-1 time axis
PANEL_W      <- 7.3   # panel size in inches, fixed so labels are placed at real distances
PANEL_H      <- 3.55
LABEL_PT     <- 7.6

# The hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau
hype_curve <- function(x) 0.06 + 0.86 * exp(-((x - 0.2) / 0.075)^2) + 0.42 / (1 + exp(-(x - 0.6) / 0.075))

# Signed area of the triangle a-b-c: its sign says on which side of a-b the point c lies
turn <- function(a, b, c) sign((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]))

# Columns: set these to your table's column names
TECHNOLOGY <- "Technology"        # role: technology
POSITION   <- "Position (0-1)"    # role: position
YEARS      <- "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df <- read.csv("hype.csv", check.names = FALSE)
df <- tibble::tibble(
  !!TECHNOLOGY := c(
    "Brain-computer music interfaces", "Holographic concert performers",
    "Generative music models", "AI voice cloning", "Volumetric video capture",
    "Virtual reality concerts", "Blockchain music royalties", "AI-assisted film dubbing",
    "LED-wall virtual production", "Spatial audio mixing", "AI stem separation",
    "Lossless music streaming", "Automatic podcast transcription"
  ),
  !!POSITION := c(0.045, 0.095, 0.165, 0.205, 0.245, 0.315, 0.375, 0.435, 0.53, 0.62, 0.69, 0.83, 0.93),
  !!YEARS := c(
    "Over 10 years", "5 to 10 years",
    "2 to 5 years", "2 to 5 years", "5 to 10 years",
    "5 to 10 years", "Over 10 years", "2 to 5 years",
    "2 to 5 years", "Under 2 years", "Under 2 years",
    "Under 2 years", "Under 2 years"
  )
)

# Plot: reads only df and the constants above
df <- df |>
  filter(!is.na(.data[[POSITION]])) |>
  mutate(
    height = hype_curve(.data[[POSITION]]),
    years  = factor(.data[[YEARS]], levels = YEAR_CLASSES)
  )

curve_df <- tibble::tibble(x = seq(0, 1, length.out = 600), y = hype_curve(x))
x_lim <- c(-0.015, 1.015)
y_lim <- c(0, max(curve_df$y) * 1.16)
phase_mid <- (c(0, PHASE_LIMITS) + c(PHASE_LIMITS, 1)) / 2

# Work in inches on the fixed panel, so text widths and distances are real
to_in_x <- function(x) (x - x_lim[1]) / diff(x_lim) * PANEL_W
to_in_y <- function(y) (y - y_lim[1]) / diff(y_lim) * PANEL_H
curve_in <- cbind(to_in_x(curve_df$x), to_in_y(curve_df$y))
mx <- to_in_x(df[[POSITION]])
my <- to_in_y(df$height)
marker_r <- 0.055
slope <- (hype_curve(df[[POSITION]] + 0.005) - hype_curve(df[[POSITION]] - 0.005)) / 0.01

# Each name on one line, or broken once at the space nearest its middle
names_one <- coalesce(as.character(df[[TECHNOLOGY]]), "")
names_two <- vapply(names_one, function(s) {
  gaps <- gregexpr(" ", s)[[1]]
  if (gaps[1] < 0) return(s)
  cut <- gaps[which.min(abs(gaps - nchar(s) / 2))]
  paste0(substr(s, 1, cut - 1), "\n", substr(s, cut + 1, nchar(s)))
}, character(1), USE.NAMES = FALSE)
text_w <- function(s) {
  widths <- vapply(strsplit(s, "\n"), function(parts) max(systemfonts::string_width(c(parts, " "), size = LABEL_PT, res = 72)), numeric(1))
  widths / 72 + 0.04
}
line_h <- LABEL_PT / 72 * 1.2
lab_text <- cbind(names_one, names_two)
two_lines <- grepl("\n", names_two)
lab_w <- cbind(text_w(names_one), ifelse(two_lines, text_w(names_two), NA))  # NA: a name that cannot break
lab_h <- cbind(rep(line_h, nrow(df)), rep(2 * line_h, nrow(df)))

# Areas kept free of labels: the legend (top right) and the note (bottom right)
blocked <- list(
  c(PANEL_W - 1.25, PANEL_W, PANEL_H - 0.95, PANEL_H),
  c(PANEL_W - 2.35, PANEL_W, 0, 0.28)
)

# Greedy placement: each label tries the side with room first, nearest distance first
dirs <- list(left = c(-1, 0), right = c(1, 0), up = c(0, 1), down = c(0, -1),
             upleft = c(-0.7, 0.7), upright = c(0.7, 0.7), downleft = c(-0.7, -0.7), downright = c(0.7, -0.7))
pad <- 0.03
placed <- list()
leaders <- list()
labels_df <- tibble::tibble(label = character(0), lx = numeric(0), ly = numeric(0),
                            sx = numeric(0), sy = numeric(0), ex = numeric(0), ey = numeric(0))
for (i in seq_len(nrow(df))) {
  order_dirs <- if (slope[i] > 1) {
    c("left", "upleft", "downright", "right", "up", "down", "downleft", "upright")
  } else if (slope[i] < -1) {
    c("right", "upright", "downleft", "left", "up", "down", "downright", "upleft")
  } else {
    c("up", "down", "upleft", "upright", "downleft", "downright", "left", "right")
  }
  # at each distance: one line before two, and the label centred before it slides along its side
  cands <- expand.grid(slide = c(0, -0.8, 0.8), dir = order_dirs, wrap = 1:2,
                       dist = c(0.09, 0.2, 0.35, 0.5, 0.7, 0.9, 1.15, 1.4), stringsAsFactors = FALSE)
  row <- tibble::tibble(label = names_one[i], lx = mx[i] + 0.11, ly = my[i], sx = NA, sy = NA, ex = NA, ey = NA)
  for (k in seq_len(nrow(cands))) {
    v <- dirs[[cands$dir[k]]]
    dist <- cands$dist[k]
    wrap <- cands$wrap[k]
    w <- lab_w[i, wrap]
    h <- lab_h[i, wrap]
    if (is.na(w)) next
    if (cands$slide[k] != 0 && v[1] != 0 && v[2] != 0) next
    ax <- mx[i] + v[1] * dist
    ay <- my[i] + v[2] * dist
    # the box starts at the end of the offset, on the side facing away from the marker
    x0 <- if (v[1] < 0) ax - w else if (v[1] > 0) ax else ax - w / 2 + cands$slide[k] * w / 2
    y0 <- if (v[2] < 0) ay - h else if (v[2] > 0) ay else ay - h / 2 + cands$slide[k] * h / 2
    box <- c(x0, x0 + w, y0, y0 + h)
    if (box[1] < 0.02 || box[2] > PANEL_W - 0.02 || box[3] < 0.02 || box[4] > PANEL_H - 0.02) next
    on_curve <- curve_in[, 1] > box[1] - pad & curve_in[, 1] < box[2] + pad &
      curve_in[, 2] > box[3] - pad & curve_in[, 2] < box[4] + pad
    if (any(on_curve)) next
    near_x <- pmax(box[1] - mx, 0, mx - box[2])
    near_y <- pmax(box[3] - my, 0, my - box[4])
    if (any(sqrt(near_x^2 + near_y^2) < marker_r + pad)) next
    hits_box <- vapply(c(placed, blocked), function(b) {
      !(box[2] + pad < b[1] || box[1] - pad > b[2] || box[4] + pad < b[3] || box[3] - pad > b[4])
    }, logical(1))
    if (any(hits_box)) next
    on_leader <- vapply(leaders, function(s) {
      t <- seq(0, 1, length.out = 25)
      px <- s[1] + t * (s[3] - s[1])
      py <- s[2] + t * (s[4] - s[2])
      any(px > box[1] - pad & px < box[2] + pad & py > box[3] - pad & py < box[4] + pad)
    }, logical(1))
    if (any(on_leader)) next
    seg <- rep(NA_real_, 4)
    if (dist > 0.12) {
      # leader from the nearest point of the label to the marker's edge
      sx <- min(max(mx[i], box[1]), box[2])
      sy <- min(max(my[i], box[3]), box[4])
      len <- sqrt((sx - mx[i])^2 + (sy - my[i])^2)
      seg <- c(sx, sy, mx[i] + (sx - mx[i]) / len * marker_r, my[i] + (sy - my[i]) / len * marker_r)
      crosses <- vapply(leaders, function(s) {
        turn(seg[1:2], seg[3:4], s[1:2]) * turn(seg[1:2], seg[3:4], s[3:4]) < 0 &&
          turn(s[1:2], s[3:4], seg[1:2]) * turn(s[1:2], s[3:4], seg[3:4]) < 0
      }, logical(1))
      if (any(crosses)) next
      t <- seq(0, 1, length.out = 40)
      px <- seg[1] + t * (seg[3] - seg[1])
      py <- seg[2] + t * (seg[4] - seg[2])
      close_marker <- vapply(setdiff(seq_along(mx), i), function(j) {
        min(sqrt((px - mx[j])^2 + (py - my[j])^2)) < marker_r + 0.02
      }, logical(1))
      if (any(close_marker)) next
      through_label <- vapply(placed, function(b) any(px > b[1] & px < b[2] & py > b[3] & py < b[4]), logical(1))
      if (any(through_label)) next
      leaders[[length(leaders) + 1]] <- seg
    }
    placed[[length(placed) + 1]] <- box
    row <- tibble::tibble(label = lab_text[i, wrap], lx = box[1] + 0.02, ly = (box[3] + box[4]) / 2,
                          sx = seg[1], sy = seg[2], ex = seg[3], ey = seg[4])
    break
  }
  labels_df <- bind_rows(labels_df, row)
}

# Back from inches to data units
from_in_x <- function(v) x_lim[1] + v / PANEL_W * diff(x_lim)
from_in_y <- function(v) y_lim[1] + v / PANEL_H * diff(y_lim)
labels_df <- labels_df |> mutate(across(c(lx, sx, ex), from_in_x), across(c(ly, sy, ey), from_in_y))
leader_df <- filter(labels_df, !is.na(sx))

title <- "Hype Curve of Media Technology · curve-hype-maturity · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_vline(xintercept = PHASE_LIMITS, color = INK_MUTED, linewidth = 0.3) +
  geom_line(data = curve_df, aes(x = x, y = y), color = INK, linewidth = 0.9, lineend = "round") +
  geom_segment(data = leader_df, aes(x = sx, y = sy, xend = ex, yend = ey), color = INK_MUTED, linewidth = 0.3) +
  geom_point(data = df, aes(x = .data[[POSITION]], y = height, fill = years, shape = years),
             size = 3.4, stroke = 0.45, color = INK) +
  geom_text(data = labels_df, aes(x = lx, y = ly, label = label),
            size = LABEL_PT / .pt, color = INK, hjust = 0, vjust = 0.5, lineheight = 0.95) +
  annotate("text", x = x_lim[2] - 0.004, y = y_lim[1] + diff(y_lim) * 0.035,
           label = "Positions are illustrative assessments", hjust = 1, vjust = 0.5,
           size = 7 / .pt, color = INK_SOFT, fontface = "italic") +
  scale_fill_manual(values = CLASS_COLORS, limits = YEAR_CLASSES, drop = FALSE, name = YEARS) +
  scale_shape_manual(values = CLASS_SHAPES, limits = YEAR_CLASSES, drop = FALSE, name = YEARS) +
  scale_x_continuous(breaks = phase_mid, labels = PHASES, limits = x_lim, expand = expansion(0)) +
  scale_y_continuous(breaks = NULL, limits = y_lim, expand = expansion(0)) +
  labs(x = "Time", y = "Expectations", title = title) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background        = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background       = element_rect(fill = PAGE_BG, color = NA),
    panel.grid             = element_blank(),
    axis.line              = element_line(color = INK_SOFT, linewidth = 0.4,
                                          arrow = grid::arrow(length = unit(0.07, "in"), type = "closed")),
    axis.ticks             = element_blank(),
    axis.title             = element_text(color = INK, size = 10),
    axis.title.x           = element_text(margin = margin(t = 4)),
    axis.text.x            = element_text(color = INK_SOFT, size = 9, margin = margin(t = 4)),
    plot.title             = element_text(color = INK, size = title_size, margin = margin(b = 6)),
    legend.position        = "inside",
    legend.position.inside = c(0.995, 0.99),
    legend.justification   = c(1, 1),
    legend.background      = element_rect(fill = ELEVATED_BG, color = NA),
    legend.margin          = margin(5, 7, 5, 7),
    legend.key.size        = unit(0.16, "in"),
    legend.text            = element_text(color = INK_SOFT, size = 8),
    legend.title           = element_text(color = INK, size = 9),
    panel.widths           = unit(PANEL_W, "in"),
    panel.heights          = unit(PANEL_H, "in"),
    plot.margin            = margin(10, 14, 8, 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
