#' anyplot.ai
#' piano-roll-midi: MIDI Piano Roll Visualization
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-03

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp for marks (colored bars on the page), low -> high
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Piano keyboard row backgrounds: white-key rows lighter, black-key rows clearly darker
KEY_WHITE <- if (THEME == "light") "#EBE7DC" else "#2B2B27"
KEY_BLACK <- if (THEME == "light") "#C8C2AE" else "#121210"

# Constants
NOTE_NAMES        <- c("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
BLACK_KEYS        <- c(1L, 3L, 6L, 8L, 10L)  # pitch classes of the black keys
BEATS_PER_MEASURE <- 4                       # 4/4 time
VELOCITY_BREAKS   <- c(0, 32, 64, 96, 127)   # MIDI velocity domain, labeled pp..ff
DYNAMICS          <- c("pp", "p", "mf", "f", "ff")

# Columns: set these to your table's column names
START    <- "Start (beats)"       # role: start
DURATION <- "Duration (beats)"    # role: duration
PITCH    <- "Pitch"               # role: pitch
VELOCITY <- "Velocity"            # role: velocity

# Data: replace this block with your own table, for example df <- read.csv("notes.csv", check.names = FALSE)
set.seed(42)

# Right hand: eighth notes (0.5 beat each), melodic lines building to a climax in m6
rh_pitches <- c(
  60, 62, 64, 67, 69, 67, 64, 62,   # m1: gentle ascent/descent
  60, 64, 67, 72, 71, 69, 67, 65,   # m2: arpeggiated C chord
  64, 67, 69, 72, 74, 72, 69, 67,   # m3: E-based run
  65, 67, 69, 72, 71, 72, 69, 67,   # m4: F-based figure
  64, 67, 71, 72, 74, 76, 74, 72,   # m5: climbing higher
  71, 72, 74, 76, 77, 79, 77, 76,   # m6: climax in upper register
  74, 72, 71, 69, 67, 65, 64, 62,   # m7: long descent
  60, 62, 64, 65, 64, 62, 60, 60    # m8: quiet resolution to C4
)
rh_starts <- seq(0, 31.5, by = 0.5)

# Velocity arc: mf start -> ff climax (m6) -> p resolution
vel_raw <- c(
  seq(55,  70, length.out = 8L),
  seq(68,  82, length.out = 8L),
  seq(80,  90, length.out = 8L),
  seq(88,  95, length.out = 8L),
  seq(93, 103, length.out = 8L),
  seq(103, 118, length.out = 8L),
  seq(112,  85, length.out = 8L),
  seq(80,   48, length.out = 8L)
)
rh_vel <- pmin(pmax(round(vel_raw + rnorm(64L, 0, 4)), 30L), 127L)

# Left hand: bass root on every quarter beat (C-F-Am-G progression, 2 measures each)
bass_pitches <- rep(c(48L, 53L, 57L, 55L), each = 8L)
bass_starts  <- as.numeric(0:31)
bass_vel     <- pmin(pmax(round(seq(62, 72, length.out = 32L) + rnorm(32L, 0, 3)), 30L), 100L)

df <- tibble::tibble(
  !!START    := c(rh_starts, bass_starts),
  !!DURATION := c(rep(0.45, 64L), rep(0.85, 32L)),
  !!PITCH    := c(rh_pitches, bass_pitches),
  !!VELOCITY := c(rh_vel, bass_vel)
)

# Plot: reads only df and the constants above
df$end <- df[[START]] + df[[DURATION]]

# Pitch range with a 1-semitone margin
pitch_min   <- min(df[[PITCH]], na.rm = TRUE) - 1L
pitch_max   <- max(df[[PITCH]], na.rm = TRUE) + 1L
all_pitches <- seq(pitch_min, pitch_max)

# Time extent in whole measures
n_measures <- ceiling(max(df$end, na.rm = TRUE) / BEATS_PER_MEASURE)
x_max      <- n_measures * BEATS_PER_MEASURE

# Background rows by key type
white_rows <- all_pitches[!(all_pitches %% 12 %in% BLACK_KEYS)]
black_rows <- all_pitches[  all_pitches %% 12 %in% BLACK_KEYS]
bg_white   <- data.frame(ymin = white_rows - 0.5, ymax = white_rows + 0.5)
bg_black   <- data.frame(ymin = black_rows - 0.5, ymax = black_rows + 0.5)

# Y-axis: label white keys with note names
y_labels <- paste0(NOTE_NAMES[(white_rows %% 12) + 1], floor(white_rows / 12) - 1)

# Beat lines (without measure boundaries) and measure boundaries
beat_xs    <- setdiff(seq_len(x_max - 1L), seq(0, x_max, by = BEATS_PER_MEASURE))
measure_xs <- seq(0, x_max, by = BEATS_PER_MEASURE)

# Climax: the measure with the highest mean velocity
measure_idx  <- floor(df[[START]] / BEATS_PER_MEASURE)
measure_mean <- tapply(df[[VELOCITY]], measure_idx, mean, na.rm = TRUE)
climax_start <- as.numeric(names(which.max(measure_mean))) * BEATS_PER_MEASURE
climax_df    <- data.frame(xmin = climax_start, xmax = climax_start + BEATS_PER_MEASURE)
climax_label <- DYNAMICS[which.min(abs(VELOCITY_BREAKS - max(df[[VELOCITY]], na.rm = TRUE)))]

plot_title <- "piano-roll-midi · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Piano keyboard background: white keys, then black keys
  geom_rect(
    data = bg_white,
    aes(xmin = 0, xmax = x_max, ymin = ymin, ymax = ymax),
    fill = KEY_WHITE, color = NA
  ) +
  geom_rect(
    data = bg_black,
    aes(xmin = 0, xmax = x_max, ymin = ymin, ymax = ymax),
    fill = KEY_BLACK, color = NA
  ) +
  # Subtle translucent highlight on the loudest measure
  geom_rect(
    data = climax_df,
    aes(xmin = xmin, xmax = xmax, ymin = pitch_min - 0.5, ymax = pitch_max + 0.5),
    fill = SEQ_MARKS$colours[2], color = NA, alpha = 0.10
  ) +
  # Beat lines, then stronger measure boundaries
  geom_vline(xintercept = beat_xs, color = INK_SOFT, linewidth = 0.18, alpha = 0.5) +
  geom_vline(xintercept = measure_xs, color = INK, linewidth = 0.4, alpha = 0.5) +
  # MIDI notes colored by velocity
  geom_rect(
    data = df,
    aes(
      xmin = .data[[START]], xmax = end,
      ymin = .data[[PITCH]] - 0.42, ymax = .data[[PITCH]] + 0.42,
      fill = .data[[VELOCITY]]
    ),
    color = PAGE_BG, linewidth = 0.15
  ) +
  # Dynamic label at the loudest measure
  annotate(
    "text", x = climax_start + BEATS_PER_MEASURE / 2, y = pitch_max - 0.3,
    label = climax_label, color = INK, size = 3.8, fontface = "bold.italic"
  ) +
  scale_fill_gradientn(
    colours = SEQ_MARKS$colours,
    values  = SEQ_MARKS$values,
    limits  = range(VELOCITY_BREAKS),
    name    = VELOCITY,
    breaks  = VELOCITY_BREAKS,
    labels  = DYNAMICS
  ) +
  scale_x_continuous(
    name   = "Measure",
    breaks = measure_xs[-length(measure_xs)],
    labels = paste0("m", seq_len(n_measures)),
    expand = expansion(add = c(0, 0))
  ) +
  scale_y_continuous(
    name   = PITCH,
    breaks = white_rows,
    labels = y_labels,
    expand = expansion(add = c(0.5, 0.5))
  ) +
  labs(title = plot_title) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.35),
    axis.title        = element_text(color = INK,      size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK,      size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK,      size = 10),
    legend.position   = "right",
    plot.margin       = margin(12, 12, 10, 10)
  ) +
  guides(fill = guide_colorbar(barheight = 12, barwidth = 0.8))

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
