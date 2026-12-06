#' anyplot.ai
#' spectrogram-basic: Spectrogram Time-Frequency Heatmap
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}


# Constants: STFT settings
WINDOW_SIZE      <- 512  # Hann window length in samples
HOP              <- 128  # samples between windows
DYNAMIC_RANGE_DB <- 48   # dB kept below the peak
MAX_FREQ_DISPLAY <- 1000 # upper edge of the frequency axis in Hz

# Short helper: 3-tap moving average that keeps the end points; it quiets the
# noise-floor speckle without blurring the ridge, which spans many bins.
smooth_1d <- function(v) {
  n <- length(v)
  c(v[1], (v[1:(n - 2)] + v[2:(n - 1)] + v[3:n]) / 3, v[n])
}

# Columns: set these to your table's column names
TIME   <- "Time (s)"  # role: sample_rate
SIGNAL <- "Signal"    # role: signal

# Data: synthetic linear chirp sampled at 4 kHz; replace this block with your own table,
# for example df <- read.csv("signal.csv", check.names = FALSE)
set.seed(42)
sample_rate <- 4000
duration <- 4
t <- seq_len(sample_rate * duration) / sample_rate
phase <- 2 * pi * (100 * t + (800 - 100) * t^2 / (2 * duration))
df <- tibble::tibble(
  !!TIME   := t,
  !!SIGNAL := sin(phase) + 0.15 * rnorm(length(t))
)

# Plot: reads only df and the constants above
# Short-time Fourier transform of the signal column (Hann window, 75% overlap)
signal <- df[[SIGNAL]]
sample_rate <- round(1 / median(diff(df[[TIME]])))
n_samples <- length(signal)
hann_window <- 0.5 - 0.5 * cos(2 * pi * (0:(WINDOW_SIZE - 1)) / (WINDOW_SIZE - 1))

n_windows <- floor((n_samples - WINDOW_SIZE) / HOP) + 1
n_freq_bins <- WINDOW_SIZE %/% 2 + 1

freqs <- (0:(n_freq_bins - 1)) * sample_rate / WINDOW_SIZE
times <- df[[TIME]][1] - 1 / sample_rate + ((0:(n_windows - 1)) * HOP + WINDOW_SIZE / 2) / sample_rate

power_db <- matrix(0, nrow = n_windows, ncol = n_freq_bins)
for (i in seq_len(n_windows)) {
  start <- (i - 1) * HOP + 1
  segment <- signal[start:(start + WINDOW_SIZE - 1)] * hann_window
  spectrum <- fft(segment)[1:n_freq_bins]
  power_db[i, ] <- 20 * log10(Mod(spectrum) + 1e-6)
}

power_db <- t(apply(power_db, 1, smooth_1d))
power_db <- apply(power_db, 2, smooth_1d)
power_db <- pmax(power_db, max(power_db, na.rm = TRUE) - DYNAMIC_RANGE_DB)

freq_display_idx <- which(freqs <= MAX_FREQ_DISPLAY)
FREQ  <- "Frequency (Hz)"
POWER <- "Power (dB)"
spec <- tibble::tibble(
  !!TIME  := rep(times, times = length(freq_display_idx)),
  !!FREQ  := rep(freqs[freq_display_idx], each = n_windows),
  !!POWER := as.vector(power_db[, freq_display_idx])
)

title_str <- "spectrogram-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1.0, 67 / nchar(title_str)))
subtitle_str <- sprintf(
  "Hann window, %d samples · %d-sample hop (%d%% overlap) · %d dB dynamic range",
  WINDOW_SIZE, HOP, round((WINDOW_SIZE - HOP) / WINDOW_SIZE * 100), DYNAMIC_RANGE_DB
)

p <- ggplot(spec, aes(x = .data[[TIME]], y = .data[[FREQ]], fill = .data[[POWER]])) +
  geom_raster() +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
    guide = guide_colorbar(barwidth = unit(0.35, "cm"), barheight = unit(6, "cm"))
  ) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  labs(x = TIME, y = FREQ, fill = POWER, title = title_str, subtitle = subtitle_str) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = title_fontsize),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    plot.margin       = margin(10, 10, 10, 10)
  )


# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
