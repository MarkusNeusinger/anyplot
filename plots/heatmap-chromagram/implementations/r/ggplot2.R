#' anyplot.ai
#' heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-24

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp (fields: coloured cells fill the plot), stops per theme
SEQ_FIELDS <- if (THEME == "light") {
    list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
    list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
TIME        <- "Time (seconds)"  # role: time
PITCH_CLASS <- "Pitch class"     # role: pitch_class
ENERGY      <- "Energy"          # role: energy
CHORD       <- "Chord"           # role: extra

# Data: replace this block with your own table, for example df <- read.csv("chroma.csv", check.names = FALSE)
# Synthetic chroma features for a I-vi-IV-V chord progression in C major
set.seed(42)
n_frames    <- 80
pitch_names <- c("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
chords <- list(
    C  = c(1, 5, 8),   # C major: C, E, G
    Am = c(10, 1, 5),  # A minor: A, C, E
    F  = c(6, 10, 1),  # F major: F, A, C
    G  = c(8, 12, 3)   # G major: G, B, D
)
chord_seq <- rep(names(chords), each = n_frames / length(chords))

# Background noise plus chord energy peaks, one 12 x n_frames matrix
energy_mat <- matrix(pmax(0, rnorm(12 * n_frames, mean = 0.05, sd = 0.04)), nrow = 12)
for (f in seq_len(n_frames)) {
    active <- chords[[chord_seq[f]]]
    energy_mat[active, f] <- pmin(1, pmax(0, rnorm(length(active), mean = 0.78, sd = 0.07)))
}

df <- tibble::tibble(
    !!TIME        := rep(seq(0, 8, length.out = n_frames), each = 12),
    !!PITCH_CLASS := rep(pitch_names, times = n_frames),
    !!ENERGY      := as.vector(energy_mat),
    !!CHORD       := rep(chord_seq, each = 12)
)

# Plot: reads only df and the constants above
frames <- sort(unique(df[[TIME]]))
step   <- median(diff(frames))
x_span <- diff(range(frames)) + step

# Chord regions: a boundary halfway between frames where the chord changes, a label at each run's middle
frame_chord <- df[[CHORD]][match(frames, df[[TIME]])]
run_id      <- cumsum(c(TRUE, frame_chord[-1] != frame_chord[-length(frame_chord)]))
boundaries  <- (frames[-1] + frames[-length(frames)])[diff(run_id) == 1] / 2
run_middle  <- tapply(frames, run_id, function(t) mean(range(t)))
run_label   <- tapply(frame_chord, run_id, function(c) c[1])

df[[PITCH_CLASS]] <- factor(df[[PITCH_CLASS]], levels = unique(df[[PITCH_CLASS]]))

plot_title <- "heatmap-chromagram · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[TIME]], y = .data[[PITCH_CLASS]], fill = .data[[ENERGY]])) +
    geom_tile(width = step) +
    # Thin dashed separators at chord-change boundaries
    geom_vline(
        xintercept = boundaries,
        color = INK_SOFT, linewidth = 0.4, linetype = "dashed"
    ) +
    scale_fill_gradientn(
        colours = SEQ_FIELDS$colours,
        values  = SEQ_FIELDS$values,
        limits  = c(0, 1),
        breaks  = c(0, 0.25, 0.5, 0.75, 1.0)
    ) +
    # Primary axis: seconds; secondary axis: chord name per region
    scale_x_continuous(
        limits = range(frames) + c(-1, 1) * step / 2,
        expand = c(0, 0),
        sec.axis = sec_axis(
            ~ .,
            breaks = run_middle,
            labels = run_label,
            name   = CHORD
        )
    ) +
    scale_y_discrete(expand = c(0, 0)) +
    # coord_fixed: lock the panel to a square so the plot fills the square canvas
    coord_fixed(ratio = x_span / nlevels(df[[PITCH_CLASS]])) +
    labs(
        title = plot_title,
        x     = TIME,
        y     = PITCH_CLASS,
        fill  = ENERGY
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_blank(),
        panel.grid.minor  = element_blank(),
        panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.5),
        axis.title        = element_text(color = INK,      size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        axis.text.x.top   = element_text(color = INK,      size = 9, face = "bold"),
        axis.title.x.top  = element_text(color = INK_SOFT, size = 9),
        axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.3),
        plot.title        = element_text(color = INK, size = 12),
        plot.margin       = margin(12, 12, 12, 12, "pt"),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        legend.title      = element_text(color = INK, size = 10),
        legend.position   = "right",
        legend.key.height = unit(0.3, "in"),
        legend.key.width  = unit(0.25, "in")
    )

# Save — square canvas: 6 x 6 in at 400 dpi = 2400 x 2400 px
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 6,
    height   = 6,
    units    = "in",
    dpi      = 400
)
