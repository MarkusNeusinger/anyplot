#' anyplot.ai
#' sheet-music-melody: Sheet Music with One Melody on a Five-Line Staff
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 85/100 | Created: 2027-01-01

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Constants: the tune's name, origin, key and meter (set these for your melody)
TUNE_NAME      <- "Frère Jacques"
TUNE_CREDIT    <- "Traditional, France"
KEY            <- "D major"
TIME_SIGNATURE <- c(4, 4)  # quarter notes per measure over the note value

# Notation of the treble clef: positions in half line distances above the bottom line (E4 = 0)
KEY_FIFTHS  <- c("C major" = 0, "G major" = 1, "D major" = 2, "A major" = 3, "E major" = 4,
                 "B major" = 5, "F# major" = 6, "F major" = -1, "Bb major" = -2,
                 "Eb major" = -3, "Ab major" = -4, "Db major" = -5, "Gb major" = -6)
SHARP_ORDER <- c("F", "C", "G", "D", "A", "E", "B")
SHARP_STEPS <- c(8, 5, 9, 6, 3, 7, 4)
FLAT_ORDER  <- c("B", "E", "A", "D", "G", "C", "F")
FLAT_STEPS  <- c(4, 7, 3, 6, 2, 5, 1)
NOTE_LETTERS <- c("C", "D", "E", "F", "G", "A", "B")
MEASURES_PER_STAFF <- 4
STAFF_WIDTH <- 100   # staff length in layout units; one line distance is 2 units
STAFF_GAP   <- 27    # distance between the bottom lines of two staves
STEM_LENGTH <- 7     # three and a half line distances
WHOLE   <- 4         # note values in quarter notes
HALF    <- 2
QUARTER <- 1

staff_step <- function(letter, octave) match(letter, NOTE_LETTERS) - 1 + 7 * octave - 30

ellipse <- function(x, y, a, b, angle, n = 48) {
  t <- seq(0, 2 * pi, length.out = n)
  tibble(x = x + a * cos(t) * cos(angle) - b * sin(t) * sin(angle),
         y = y + a * cos(t) * sin(angle) + b * sin(t) * cos(angle))
}

# Sharp, flat and natural as strokes around (x, y); piece tells the strokes apart, w is a width factor
accidental_shape <- function(kind, x, y) {
  if (kind == "sharp") {
    tibble(piece = rep(1:4, each = 2), w = rep(c(1, 1, 2.4, 2.4), each = 2),
           x = x + c(-0.4, -0.4, 0.4, 0.4, -0.9, 0.9, -0.9, 0.9),
           y = y + c(-2.6, 2.9, -2.9, 2.6, 0.7, 1.3, -1.3, -0.7))
  } else if (kind == "natural") {
    tibble(piece = rep(1:4, each = 2), w = rep(c(1, 1, 2.4, 2.4), each = 2),
           x = x + c(-0.5, -0.5, 0.5, 0.5, -0.5, 0.5, -0.5, 0.5),
           y = y + c(2.9, -1.3, 1.3, -2.9, 0.8, 1.3, -1.3, -0.8))
  } else {
    bowl <- spline(1:5, c(-0.55, 0.3, 0.75, 0.3, -0.55), n = 24)$y
    bowl_y <- spline(1:5, c(-1.0, -0.5, 0.6, 1.2, 0.4), n = 24)$y
    tibble(piece = c(1, 1, rep(2, 24)), w = c(1, 1, rep(1.8, 24)),
           x = x + c(-0.55, -0.55, bowl), y = y + c(4.2, -1.0, bowl_y))
  }
}

# Columns: set these to your table's column names
MEASURE  <- "Measure"                   # role: measure
BEAT     <- "Beat"                      # role: beat
PITCH    <- "Pitch"                     # role: pitch
DURATION <- "Duration (quarter notes)"  # role: duration

# Data: replace this block with your own table, for example df <- read.csv("melody.csv", check.names = FALSE)
phrases <- tribble(
  ~phrase, ~beat, ~pitch, ~duration,
  1, 1,   "D4",  1,   1, 2,   "E4",  1,   1, 3,   "F#4", 1,   1, 4, "D4",  1,
  2, 1,   "F#4", 1,   2, 2,   "G4",  1,   2, 3,   "A4",  2,
  3, 1,   "A4",  0.5, 3, 1.5, "B4",  0.5, 3, 2,   "A4",  0.5, 3, 2.5, "G4", 0.5,
  3, 3,   "F#4", 1,   3, 4,   "D4",  1,
  4, 1,   "D4",  1,   4, 2,   "A3",  1,   4, 3,   "D4",  2
)
df <- bind_rows(lapply(1:2, function(r) mutate(phrases, measure = 2 * phrase - 2 + r))) |>
  arrange(measure, beat) |>
  transmute(!!MEASURE := as.integer(measure), !!BEAT := beat,
            !!PITCH := pitch, !!DURATION := duration)

# Plot: reads only df and the constants above
notes <- df |>
  transmute(measure = .data[[MEASURE]], beat = .data[[BEAT]],
            pitch = trimws(as.character(.data[[PITCH]])), dur = .data[[DURATION]]) |>
  filter(!is.na(measure), !is.na(beat), !is.na(dur)) |>
  arrange(measure, beat) |>
  mutate(measure = match(measure, sort(unique(measure))),
         pitch = if_else(grepl("^[A-G][#b]?-?[0-9]+$", pitch), pitch, NA_character_),
         is_rest = is.na(pitch),
         letter = substr(pitch, 1, 1),
         alter = case_when(grepl("#", pitch) ~ 1, grepl("^[A-G]b", pitch) ~ -1, TRUE ~ 0),
         octave = suppressWarnings(as.integer(sub("^[A-G][#b]?(-?[0-9]+)$", "\\1", pitch))),
         step = staff_step(letter, octave),
         dotted = dur %in% c(3, 1.5, 0.75),
         base = if_else(dotted, dur / 1.5, dur))

# Key signature and the accidentals a note needs against it and earlier notes of its measure
fifths <- unname(KEY_FIFTHS[KEY])
key_letters <- if (fifths > 0) SHARP_ORDER[seq_len(fifths)] else FLAT_ORDER[seq_len(-fifths)]
key_steps <- if (fifths > 0) SHARP_STEPS[seq_len(fifths)] else FLAT_STEPS[seq_len(-fifths)]
key_alter <- setNames(rep(sign(fifths), length(key_letters)), key_letters)
notes$accidental <- NA_character_
for (m in unique(notes$measure)) {
  state <- list()
  for (i in which(notes$measure == m & !notes$is_rest)) {
    id <- paste0(notes$letter[i], notes$octave[i])
    current <- if (!is.null(state[[id]])) state[[id]] else unname(coalesce(key_alter[notes$letter[i]], 0))
    if (notes$alter[i] != current) {
      notes$accidental[i] <- c("flat", "natural", "sharp")[notes$alter[i] + 2]
      state[[id]] <- notes$alter[i]
    }
  }
}

# A measure that repeats the one before it note for note is marked in color
n_measures <- max(notes$measure)
signature <- sapply(seq_len(n_measures), function(m) {
  s <- notes[notes$measure == m, ]
  paste(s$beat, s$pitch, s$dur, collapse = "|")
})
repeats <- c(FALSE, signature[-1] == signature[-n_measures] & signature[-1] != "")
notes$col <- if_else(repeats[notes$measure], BRAND, INK)

# Horizontal layout: each event takes room that grows with its length, less than in proportion
n_staves <- ceiling(n_measures / MEASURES_PER_STAFF)
staff_y <- -(seq_len(n_staves) - 1) * STAFF_GAP
key_width <- 2.4 * length(key_letters)
header_width <- function(s) 7.5 + key_width + if (s == 1) 5 else 1.5
notes <- notes |>
  mutate(staff = (measure - 1) %/% MEASURES_PER_STAFF + 1,
         lead = if_else(is.na(accidental), 0, 2.3),
         weight = 2.6 + 2.8 * sqrt(dur) + lead + if_else(dotted, 1.2, 0)) |>
  group_by(measure) |>
  mutate(offset = 1.6 + cumsum(weight) - weight) |>
  ungroup()
measures <- tibble(measure = seq_len(n_measures)) |>
  left_join(notes |> group_by(measure) |> summarise(raw = 1.6 + sum(weight) + 0.8), by = "measure") |>
  mutate(raw = coalesce(raw, 4 * TIME_SIGNATURE[1]),
         staff = (measure - 1) %/% MEASURES_PER_STAFF + 1) |>
  group_by(staff) |>
  mutate(scale = (STAFF_WIDTH - header_width(first(staff))) / sum(raw),
         x0 = header_width(first(staff)) + scale * (cumsum(raw) - raw),
         x1 = x0 + scale * raw) |>
  ungroup()
notes <- notes |>
  left_join(select(measures, measure, x0, scale), by = "measure") |>
  mutate(x = x0 + scale * offset + lead + 1.5,
         yb = staff_y[staff],
         y = yb + step,
         stem_up = step < 4)

# Size of one layout unit on the page, for text sizes and line widths
y_top <- 14
y_bottom <- staff_y[n_staves] - 11
panel_mm <- c(196, 98)
unit_mm <- min(panel_mm[1] / (STAFF_WIDTH + 4), panel_mm[2] / (y_top - y_bottom))
lw <- function(units) units * unit_mm / 0.753
txt <- function(units) units * unit_mm / 0.72

paths <- list()
polys <- list()
add_path <- function(x, y, width, col = INK) {
  paths[[length(paths) + 1]] <<- tibble(x = x, y = y, lw = lw(width), col = col)
}
add_poly <- function(x, y, fill) {
  polys[[length(polys) + 1]] <<- tibble(x = x, y = y, fill = fill)
}

# Staves, clefs, key and time signatures, bar lines
clef_x <- c(-1.1, -1.0, 0.0, 0.8, 0.9, 0.6, 0.35, 0.5, 0.9, 0.7, -0.3, -1.3, -1.2, -0.2, 0.9,
            -0.6, -1.7, -1.4, 0.2, 1.6, 2.0, 1.2, 0.0, -0.4, 0.2)
clef_y <- c(-2.5, -3.3, -3.6, -2.9, -1.5, 2.0, 5.5, 8.5, 10.5, 11.7, 11.0, 9.3, 7.8, 6.6, 5.6,
            4.6, 3.0, 0.9, -0.1, 0.6, 2.2, 3.4, 3.2, 2.3, 1.6)
clef_w <- c(0.35, 0.35, 0.3, 0.28, 0.26, 0.24, 0.22, 0.22, 0.24, 0.24, 0.26, 0.34, 0.42, 0.46, 0.46,
            0.5, 0.58, 0.55, 0.4, 0.5, 0.6, 0.5, 0.36, 0.3, 0.28)
clef_t <- seq(1, length(clef_x), length.out = 240)
clef <- tibble(x = spline(seq_along(clef_x), clef_x, xout = clef_t)$y,
               y = spline(seq_along(clef_y), clef_y, xout = clef_t)$y,
               w = approx(seq_along(clef_w), clef_w, xout = clef_t)$y)
for (s in seq_len(n_staves)) {
  for (line in seq(0, 8, by = 2)) add_path(c(0, STAFF_WIDTH), staff_y[s] + c(line, line), 0.13)
  add_path(clef$x + 3.6, staff_y[s] + clef$y, clef$w)
  for (k in seq_along(key_steps)) {
    shape <- accidental_shape(if (fifths > 0) "sharp" else "flat", 8.6 + 2.4 * (k - 1), staff_y[s] + key_steps[k])
    for (pc in unique(shape$piece)) {
      seg <- shape[shape$piece == pc, ]
      add_path(seg$x, seg$y, 0.17 * seg$w[1])
    }
  }
}
for (i in seq_len(nrow(measures))) {
  yb <- staff_y[measures$staff[i]]
  last_of_piece <- measures$measure[i] == n_measures
  if (last_of_piece) {
    add_path(rep(measures$x1[i] - 2.0, 2), yb + c(0, 8), 0.15)
    add_poly(measures$x1[i] - c(1.0, 0, 0, 1.0), yb + c(0, 0, 8, 8), INK)
  } else {
    add_path(rep(measures$x1[i], 2), yb + c(0, 8), 0.15)
  }
}

# Notes: ledger lines, heads, stems, flags, beams, dots and accidentals
sounding <- notes |> filter(!is_rest)
for (i in seq_len(nrow(sounding))) {
  n <- sounding[i, ]
  ledgers <- c(if (n$step <= -2) seq(-2, n$step, by = -2), if (n$step >= 10) seq(10, n$step, by = 2))
  for (l in ledgers) add_path(n$x + c(-2.0, 2.0), n$yb + c(l, l), 0.2)
  if (n$base >= WHOLE) {
    outer <- ellipse(n$x, n$y, 1.55, 0.95, 0.1)
    inner <- ellipse(n$x, n$y, 0.75, 0.5, -0.9)
  } else {
    outer <- ellipse(n$x, n$y, 1.32, 0.86, 0.35)
    inner <- ellipse(n$x, n$y, 0.98, 0.42, 0.6)
  }
  add_poly(outer$x, outer$y, n$col)
  if (n$base >= HALF) add_poly(inner$x, inner$y, PAGE_BG)
  if (n$dotted) {
    polys[[length(polys) + 1]] <- ellipse(n$x + 2.4, n$yb + n$step + (n$step %% 2 == 0), 0.38, 0.38, 0) |>
      mutate(fill = n$col)
  }
  if (!is.na(n$accidental)) {
    shape <- accidental_shape(n$accidental, n$x - 3.0, n$y)
    for (pc in unique(shape$piece)) {
      seg <- shape[shape$piece == pc, ]
      add_path(seg$x, seg$y, 0.17 * seg$w[1], n$col)
    }
  }
}

# Eighth notes at a whole beat and the half beat after it share a beam
eighths <- sounding |> filter(base < QUARTER, !dotted)
pairs <- eighths |>
  filter(beat %% 1 == 0) |>
  inner_join(eighths |> filter(beat %% 1 == 0.5) |> mutate(beat = beat - 0.5),
             by = c("measure", "beat"), suffix = c("", "_2"))
beamed <- c(paste(pairs$measure, pairs$beat), paste(pairs$measure, pairs$beat + 0.5))
for (i in seq_len(nrow(pairs))) {
  pr <- pairs[i, ]
  far <- c(pr$step, pr$step_2) - 4
  up <- if (abs(far[1]) == abs(far[2]) && sign(far[1]) != sign(far[2])) FALSE else far[which.max(abs(far))] < 0
  dir <- if (up) 1 else -1
  sx <- if (up) c(pr$x, pr$x_2) + 1.2 else c(pr$x, pr$x_2) - 1.2
  slope <- max(-1.5, min(1.5, pr$step_2 - pr$step))
  ends <- c(0, slope)
  shift <- if (up) max(c(pr$y, pr$y_2) + STEM_LENGTH - ends) else min(c(pr$y, pr$y_2) - STEM_LENGTH - ends)
  tip <- ends + shift
  add_path(rep(sx[1], 2), c(pr$y + 0.3 * dir, tip[1]), 0.16, pr$col)
  add_path(rep(sx[2], 2), c(pr$y_2 + 0.3 * dir, tip[2]), 0.16, pr$col_2)
  add_poly(c(sx, rev(sx)), c(tip, rev(tip) - 1.0 * dir), pr$col)
}
flag_dx <- c(0, 0.3, 1.2, 2.0, 2.1, 1.6)
flag_dy <- c(0, -1.2, -2.4, -3.8, -5.2, -6.2)
for (i in seq_len(nrow(sounding))) {
  n <- sounding[i, ]
  if (n$base >= WHOLE || paste(n$measure, n$beat) %in% beamed) next
  dir <- if (n$stem_up) 1 else -1
  sx <- n$x + 1.2 * dir
  tip <- n$y + STEM_LENGTH * dir
  add_path(c(sx, sx), c(n$y + 0.3 * dir, tip), 0.16, n$col)
  if (n$base < QUARTER) {
    fl <- spline(seq_along(flag_dx), flag_dx, n = 30)$y
    fy <- spline(seq_along(flag_dy), flag_dy, n = 30)$y
    add_path(sx + fl, tip + fy * dir, 0.34, n$col)
  }
}

# Rests in the middle of the staff, each as its own sign
rests <- notes |> filter(is_rest)
for (i in seq_len(nrow(rests))) {
  r <- rests[i, ]
  xr <- r$x - 0.4
  if (r$base >= WHOLE) add_poly(xr + c(-1.3, 1.3, 1.3, -1.3), r$yb + c(5, 5, 6, 6), r$col)
  if (r$base >= HALF && r$base < WHOLE) add_poly(xr + c(-1.3, 1.3, 1.3, -1.3), r$yb + c(4, 4, 5, 5), r$col)
  if (r$base >= QUARTER && r$base < HALF) {
    qx <- spline(1:6, c(-0.6, 0.7, -0.5, 0.7, -0.6, -0.1), n = 40)$y
    qy <- spline(1:6, c(7.0, 5.5, 4.2, 2.8, 2.5, 1.2), n = 40)$y
    add_path(xr + qx, r$yb + qy, 0.42, r$col)
  }
  if (r$base < QUARTER) {
    ex <- spline(1:4, c(-0.6, 0.0, 0.8, -0.3), n = 30)$y
    ey <- spline(1:4, c(5.2, 4.8, 5.6, 2.2), n = 30)$y
    add_path(xr + ex, r$yb + ey, 0.26, r$col)
    polys[[length(polys) + 1]] <- ellipse(xr - 0.5, r$yb + 5.3, 0.5, 0.5, 0) |> mutate(fill = r$col)
  }
  if (r$dotted) {
    polys[[length(polys) + 1]] <- ellipse(xr + 2.2, r$yb + 5, 0.38, 0.38, 0) |> mutate(fill = r$col)
  }
}

path_df <- bind_rows(paths, .id = "id")
poly_df <- bind_rows(polys, .id = "id")

# Text: time signature, measure numbers, note names, credit and the color key
name_y <- min(-6, min(c(sounding$step, 0)) - 3.2)
note_names <- sounding |>
  mutate(label = paste0(letter, c("♭", "", "♯")[alter + 2], octave), ty = yb + name_y)
time_sig <- tibble(x = 7.5 + key_width + 2.3, y = staff_y[1] + c(6, 2), label = as.character(TIME_SIGNATURE))
bar_numbers <- measures |> group_by(staff) |> slice(1) |> ungroup() |>
  mutate(x = 1.0, y = staff_y[staff] + 10.6, label = as.character(measure))
title <- paste(TUNE_NAME, "sheet-music-melody · r · ggplot2 · anyplot.ai", sep = " · ")
title_size <- round(12 * min(1, 67 / nchar(title)))

p <- ggplot() +
  geom_path(data = path_df, aes(x, y, group = id, linewidth = lw, colour = col), lineend = "round") +
  geom_polygon(data = poly_df, aes(x, y, group = id, fill = fill), colour = NA) +
  geom_text(data = time_sig, aes(x, y, label = label), size = txt(3.7), fontface = "bold",
            family = "DejaVu Serif", colour = INK) +
  geom_text(data = note_names, aes(x, ty, label = label, colour = col), size = txt(1.5),
            family = "DejaVu Sans") +
  geom_text(data = bar_numbers, aes(x, y, label = label), size = txt(1.5), hjust = 0,
            fontface = "italic", colour = INK_SOFT) +
  annotate("text", x = STAFF_WIDTH, y = staff_y[1] + 12.5, label = TUNE_CREDIT, hjust = 1,
           size = txt(1.6), fontface = "italic", colour = INK_SOFT) +
  scale_linewidth_identity() +
  scale_colour_identity() +
  scale_fill_identity() +
  coord_equal(xlim = c(-2, STAFF_WIDTH + 2), ylim = c(y_bottom, y_top), expand = FALSE) +
  labs(title = title) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    plot.title = element_text(colour = INK, size = title_size, face = "bold", hjust = 0.5,
                              margin = margin(b = 6)),
    plot.margin = margin(12, 12, 8, 12)
  )

if (any(repeats)) {
  key_head <- ellipse(8, staff_y[1] + 12.5, 1.0, 0.65, 0.35)
  p <- p +
    annotate("polygon", x = key_head$x, y = key_head$y, fill = BRAND) +
    annotate("text", x = 10, y = staff_y[1] + 12.5, hjust = 0,
             label = "repeats the measure before it", size = txt(1.6), colour = INK_SOFT)
}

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
