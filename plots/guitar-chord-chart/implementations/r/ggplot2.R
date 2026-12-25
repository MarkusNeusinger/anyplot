#' anyplot.ai
#' guitar-chord-chart: Guitar Chord Diagrams with Finger Positions on a Fretboard Grid
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
DARK_INK    <- "#1A1A17"
LIGHT_INK   <- "#F0EFE8"

# Imprint palette: one colour per finger, the same in every diagram and in the key
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
N_STRINGS    <- 6                                  # string 6 (low E) is drawn leftmost
NUT_HEIGHT   <- 0.12                               # the thick nut grows upward from the top fret line
N_FRETS      <- 4                                  # frets shown in every diagram
BARRE_INSET  <- 0.3                                # pulls the round barre caps back onto the end strings
OPEN_MIDI    <- c(64, 59, 55, 50, 45, 40)          # strings 1..6 in standard tuning: E4 B3 G3 D3 A2 E2
SHARP_NAMES  <- c("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
FLAT_NAMES   <- c("C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B")
FINGER_NAMES <- c("1" = "1 index", "2" = "2 middle", "3" = "3 ring", "4" = "4 little")
FINGER_COLOURS <- setNames(IMPRINT_PALETTE[seq_along(FINGER_NAMES)], FINGER_NAMES)
STATE_SHAPES <- c("Open, rings" = 1, "Not played" = 4)

# The theme's ink that contrasts more with a fill (WCAG relative luminance)
luminance <- function(hex) {
  v <- grDevices::col2rgb(hex) / 255
  v <- ifelse(v <= 0.03928, v / 12.92, ((v + 0.055) / 1.055)^2.4)
  as.numeric(c(0.2126, 0.7152, 0.0722) %*% v)
}
ink_on <- function(hex) {
  l <- vapply(hex, luminance, numeric(1))
  ifelse((l + 0.05) / (luminance(DARK_INK) + 0.05) > (luminance(LIGHT_INK) + 0.05) / (l + 0.05), DARK_INK, LIGHT_INK)
}

# Columns: set these to your table's column names
CHORD  <- "Chord"   # role: chord
STRING <- "String"  # role: string
FRET   <- "Fret"    # role: fret
FINGER <- "Finger"  # role: finger

# Data: replace this block with your own table, for example df <- read.csv("chords.csv", check.names = FALSE)
# A luthier's play-test sheet for a newly built guitar: open chords check the action at the nut,
# barre chords check the fret levelling further up the neck. Fret -1 = not played, 0 = open.
chords <- list(
  "C"         = list(fret = c(-1, 3, 2, 0, 1, 0), finger = c(NA, 3, 2, NA, 1, NA)),
  "G"         = list(fret = c(3, 2, 0, 0, 0, 3),  finger = c(2, 1, NA, NA, NA, 3)),
  "D"         = list(fret = c(-1, -1, 0, 2, 3, 2), finger = c(NA, NA, NA, 1, 3, 2)),
  "Am"        = list(fret = c(-1, 0, 2, 2, 1, 0), finger = c(NA, NA, 2, 3, 1, NA)),
  "F"         = list(fret = c(1, 3, 3, 2, 1, 1),  finger = c(1, 3, 4, 2, 1, 1)),
  "B♭"   = list(fret = c(-1, 1, 3, 3, 3, 1), finger = c(NA, 1, 2, 3, 4, 1)),
  "C♯m"  = list(fret = c(-1, 4, 6, 6, 5, 4), finger = c(NA, 1, 3, 4, 2, 1)),
  "A (barre)" = list(fret = c(5, 7, 7, 6, 5, 5),  finger = c(1, 3, 4, 2, 1, 1))
)
df <- tibble::tibble(
  !!CHORD  := rep(names(chords), each = 6),
  !!STRING := rep(6:1, times = length(chords)),
  !!FRET   := unlist(lapply(chords, `[[`, "fret")),
  !!FINGER := unlist(lapply(chords, `[[`, "finger"))
)

# Plot: reads only df and the constants above
d <- df |>
  transmute(
    chord  = factor(.data[[CHORD]], levels = unique(.data[[CHORD]])),
    string = as.integer(.data[[STRING]]),
    fret   = .data[[FRET]],
    finger = as.integer(.data[[FINGER]]),
    x      = N_STRINGS + 1 - string
  )

# Where each diagram starts: at the nut when its highest pressed fret fits, else at its lowest pressed fret
starts <- d |>
  group_by(chord) |>
  summarise(
    top  = suppressWarnings(max(fret[fret > 0], na.rm = TRUE)),
    low  = suppressWarnings(min(fret[fret > 0], na.rm = TRUE)),
    flat = grepl("♭", first(as.character(chord))),
    .groups = "drop"
  ) |>
  mutate(nut = !is.finite(top) | top <= N_FRETS, start = ifelse(nut, 1, low))

pressed <- d |>
  filter(!is.na(fret), fret > 0) |>
  left_join(starts, by = "chord") |>
  mutate(y = -(fret - start + 0.5))

# A barre: one finger that presses several strings at the same fret
barres <- pressed |>
  filter(!is.na(finger)) |>
  group_by(chord, finger, fret, y) |>
  filter(n() > 1) |>
  summarise(x_from = min(x) + BARRE_INSET, x_to = max(x) - BARRE_INSET, .groups = "drop") |>
  mutate(colour = IMPRINT_PALETTE[finger], label_ink = ink_on(colour), x_mid = (x_from + x_to) / 2)

dots <- pressed |>
  anti_join(barres, by = c("chord", "finger", "fret")) |>
  mutate(
    finger_key = factor(FINGER_NAMES[as.character(finger)], levels = FINGER_NAMES),
    label_ink  = ifelse(is.na(finger), LIGHT_INK, ink_on(IMPRINT_PALETTE[pmax(finger, 1, na.rm = TRUE)]))
  )

unpressed <- d |>
  filter(!is.na(fret), fret <= 0) |>
  mutate(state = factor(ifelse(fret == 0, "Open, rings", "Not played"), levels = names(STATE_SHAPES)))

# Names of the sounding notes, computed from the tuning and spelled as the chord spells them
notes <- d |>
  filter(!is.na(fret), fret >= 0) |>
  left_join(starts, by = "chord") |>
  mutate(
    pitch = OPEN_MIDI[string] + fret,
    note  = ifelse(flat, FLAT_NAMES[pitch %% 12 + 1], SHARP_NAMES[pitch %% 12 + 1])
  )

strings_grid <- tidyr::crossing(chord = starts$chord, x = seq_len(N_STRINGS))
frets_grid   <- tidyr::crossing(chord = starts$chord, y = -seq_len(N_FRETS))
top_lines    <- starts |> mutate(x_from = 1, x_to = N_STRINGS)
nuts         <- top_lines |> filter(nut)
fret_labels  <- starts |> filter(!nut) |> mutate(label = paste(start, "fr"))

n_chords <- nrow(starts)
n_rows   <- ceiling(n_chords / 4)
n_cols   <- ceiling(n_chords / n_rows)

plot_title <- "Luthier Play-Test Chords · guitar-chord-chart · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # strings and frets
  geom_segment(data = strings_grid, aes(x = x, xend = x, y = 0, yend = -N_FRETS),
               colour = INK, linewidth = 0.45) +
  geom_segment(data = frets_grid, aes(x = 1, xend = N_STRINGS, y = y, yend = y),
               colour = INK, linewidth = 0.45) +
  geom_segment(data = top_lines, aes(x = x_from, xend = x_to, y = 0, yend = 0),
               colour = INK, linewidth = 0.45, lineend = "butt") +
  geom_rect(data = nuts, aes(xmin = x_from - 0.02, xmax = x_to + 0.02, ymin = 0, ymax = NUT_HEIGHT),
            fill = INK, colour = NA) +
  geom_text(data = fret_labels, aes(x = 0.6, y = -0.5, label = label),
            colour = INK_SOFT, size = 3, hjust = 1, fontface = "bold") +
  # open and unplayed strings
  geom_point(data = unpressed, aes(x = x, y = 0.55, shape = state),
             colour = INK, size = 2.6, stroke = 0.9) +
  # barres and dots, coloured by finger
  geom_segment(data = barres, aes(x = x_from, xend = x_to, y = y, yend = y, colour = colour),
               linewidth = 6.2, lineend = "round") +
  geom_text(data = barres, aes(x = x_mid, y = y, label = finger, colour = label_ink),
            size = 2.9, fontface = "bold") +
  geom_point(data = dots, aes(x = x, y = y, fill = finger_key),
             shape = 21, colour = PAGE_BG, stroke = 0.4, size = 6.2) +
  geom_text(data = dots, aes(x = x, y = y, label = ifelse(is.na(finger), "", finger), colour = label_ink),
            size = 2.9, fontface = "bold") +
  # sounding notes below the strings
  geom_text(data = notes, aes(x = x, y = -N_FRETS - 0.5, label = note),
            colour = INK_SOFT, size = 2.9) +
  facet_wrap(vars(chord), nrow = n_rows, ncol = n_cols) +
  scale_colour_identity() +
  scale_fill_manual(values = FINGER_COLOURS, drop = FALSE, na.value = INK_MUTED, name = FINGER,
                    guide = guide_legend(order = 1, override.aes = list(size = 4.5, colour = PAGE_BG))) +
  scale_shape_manual(values = STATE_SHAPES, drop = FALSE, name = "Above the grid",
                     guide = guide_legend(order = 2, override.aes = list(size = 3))) +
  scale_x_continuous(limits = c(-0.1, N_STRINGS + 1.1), expand = c(0, 0)) +
  scale_y_continuous(limits = c(-N_FRETS - 0.85, 0.95), expand = c(0, 0)) +
  coord_fixed(ratio = 1.15, clip = "off") +
  labs(
    title    = plot_title,
    subtitle = "Final setup check of a new build: open chords test the action at the nut, barre chords the fret levelling up the neck",
    x = NULL, y = NULL
  ) +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, colour = NA),
    plot.title        = element_text(colour = INK, size = 11, face = "bold", hjust = 0.5,
                                     margin = margin(b = 3)),
    plot.subtitle     = element_text(colour = INK_SOFT, size = 8, hjust = 0.5, margin = margin(b = 6)),
    strip.text        = element_text(colour = INK, size = 11, face = "bold", margin = margin(b = 1)),
    panel.spacing.x   = unit(14, "pt"),
    panel.spacing.y   = unit(8, "pt"),
    legend.position   = "bottom",
    legend.box        = "horizontal",
    legend.title      = element_text(colour = INK, size = 10, face = "bold"),
    legend.text       = element_text(colour = INK_SOFT, size = 8),
    legend.key        = element_rect(fill = PAGE_BG, colour = NA),
    legend.background = element_rect(fill = PAGE_BG, colour = NA),
    legend.spacing.x  = unit(10, "pt"),
    legend.box.spacing = unit(4, "pt"),
    plot.margin       = margin(10, 16, 8, 16)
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
