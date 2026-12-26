#' anyplot.ai
#' spectrogram-basic: Spectrogram Time-Frequency Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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
WINDOW_SIZE      <- 400  # Hann window length in samples
HOP              <- 50   # samples between windows
DYNAMIC_RANGE_DB <- 50   # dB kept below the peak
MAX_FREQ_DISPLAY <- 4000 # upper edge of the frequency axis in Hz

# Columns: set these to your table's column names
TIME   <- "Time (s)"  # role: sample_rate
SIGNAL <- "Signal"    # role: signal

# Data: invented 1.5 s voice recording sampled at 10 kHz, "ah" gliding to "ee"; replace this
# block with your own table, for example df <- read.csv("signal.csv", check.names = FALSE)
set.seed(42)
sample_rate <- 10000
duration <- 1.5
t <- seq_len(sample_rate * duration) / sample_rate
f0_start <- 130
f0_end <- 100
phase0 <- 2 * pi * (f0_start * t + (f0_end - f0_start) * t^2 / (2 * duration))
f0 <- f0_start + (f0_end - f0_start) * t / duration
glide <- plogis((t - 0.75) / 0.09)  # 0 = "ah", 1 = "ee"
formants_ah <- c(730, 1090, 2440)
formants_ee <- c(270, 2290, 3010)
bandwidths <- c(90, 110, 160)
formant_gain <- c(1, 0.6, 0.3)
voice <- numeric(length(t))
for (k in 1:49) {
  freq_k <- k * f0
  envelope <- rep(0.02, length(t))  # floor 34 dB under the strongest formant
  for (j in 1:3) {
    centre <- formants_ah[j] + (formants_ee[j] - formants_ah[j]) * glide
    envelope <- envelope + formant_gain[j] / (1 + ((freq_k - centre) / bandwidths[j])^2)
  }
  voice <- voice + ifelse(freq_k < 4900, envelope, 0) * sin(k * phase0)
}
fade <- pmin(1, t / 0.05, (duration - t) / 0.05)
df <- tibble::tibble(
  !!TIME   := t,
  !!SIGNAL := voice * fade + 0.04 * rnorm(length(t))
)

# Plot: reads only df and the constants above
# Short-time Fourier transform of the signal column (Hann window, 88% overlap)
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

power_db <- power_db - max(power_db, na.rm = TRUE)
power_db <- pmax(power_db, -DYNAMIC_RANGE_DB)

freq_display_idx <- which(freqs <= MAX_FREQ_DISPLAY)
FREQ  <- "Frequency (Hz)"
POWER <- "Power\n(dB re peak)"
spec <- tibble::tibble(
  !!TIME  := rep(times, times = length(freq_display_idx)),
  !!FREQ  := rep(freqs[freq_display_idx], each = n_windows),
  !!POWER := as.vector(power_db[, freq_display_idx])
)

title_str <- "spectrogram-basic · r · ggplot2 · anyplot.ai"
title_fontsize <- round(12 * min(1.0, 67 / nchar(title_str)))
subtitle_str <- sprintf(
  "Invented voice recording, \"ah\" gliding to \"ee\" · Hann window, %d samples (%d%% overlap)",
  WINDOW_SIZE, round((WINDOW_SIZE - HOP) / WINDOW_SIZE * 100)
)

p <- ggplot(spec, aes(x = .data[[TIME]], y = .data[[FREQ]], fill = .data[[POWER]])) +
  geom_raster() +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values,
    limits = c(-DYNAMIC_RANGE_DB, 0), breaks = seq(-DYNAMIC_RANGE_DB, 0, by = 10),
    guide = guide_colorbar(barwidth = unit(0.35, "cm"), barheight = unit(6, "cm"))
  ) +
  scale_x_continuous(expand = c(0, 0), breaks = seq(0, max(df[[TIME]], na.rm = TRUE), by = 0.2)) +
  scale_y_continuous(expand = c(0, 0), breaks = seq(0, MAX_FREQ_DISPLAY, by = 500)) +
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
