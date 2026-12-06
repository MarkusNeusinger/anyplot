#' anyplot.ai
#' spectrogram-mel: Mel-Spectrogram for Audio Analysis
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 84/100 | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette (single-series marks use position 1)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Imprint sequential ramp, fields stops: coloured cells that fill the plot
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Constants
N_FFT      <- 2048L   # STFT window length
HOP_LENGTH <- 512L    # samples between frames
F_MIN      <- 80.0    # lowest mel band edge in Hz
DB_RANGE   <- 80      # dynamic range shown below the peak, in dB
KEY_FREQS  <- c(100, 250, 500, 1000, 2000, 4000, 8000)  # labelled frequencies in Hz
SPLIT_FREQ <- 1000    # boundary between fundamentals and overtones in Hz
hz_to_mel <- function(f) 2595 * log10(1 + f / 700)
mel_to_hz <- function(m) 700 * (10^(m / 2595) - 1)

# Columns: set these to your table's column names
AUDIO_SIGNAL <- "Amplitude"         # role: audio_signal
SAMPLE_RATE  <- "Sample rate (Hz)"  # role: sample_rate
N_MELS       <- "Mel bands"         # role: n_mels
TIME_S       <- "Time (s)"          # role: extra
MEL_BAND     <- "Frequency (Hz)"    # role: extra
POWER_DB     <- "Power (dB)"        # role: extra

# Data: replace this block with your own table, for example df <- read.csv("audio.csv", check.names = FALSE)
set.seed(42)
sample_rate <- 22050L
duration    <- 4.0
n_samples   <- as.integer(sample_rate * duration)
t_vec       <- seq(0, duration, length.out = n_samples + 1L)[seq_len(n_samples)]
note_freqs  <- c(261.63, 329.63, 392.00, 523.25, 659.25, 523.25, 392.00, 329.63)
note_dur    <- duration / length(note_freqs)
harm_amp    <- 0.5 * 0.6^(0:7)  # 8 harmonics with exponential amplitude decay

# C-major arpeggio with 8 harmonics and a percussive onset burst per note
audio <- numeric(n_samples)
for (i in seq_along(note_freqs)) {
  t0  <- (i - 1L) * note_dur
  idx <- which(t_vec >= t0 & t_vec < t0 + note_dur)
  dt  <- t_vec[idx] - t0
  env <- pmax(0, (1 - exp(-300 * dt)) * exp(-4 * dt))
  wave <- Reduce("+", lapply(seq_along(harm_amp), function(h) {
    harm_amp[h] * sin(2 * pi * h * note_freqs[i] * t_vec[idx])
  }))
  # Broadband noise decaying over ~25 ms
  burst_len <- min(as.integer(0.025 * sample_rate), length(idx))
  burst_env <- c(exp(-150 * dt[seq_len(burst_len)]), numeric(length(idx) - burst_len))
  audio[idx] <- env * wave + 0.18 * burst_env * rnorm(length(idx))
}
audio <- audio + 0.012 * rnorm(n_samples)

df <- tibble::tibble(
  !!AUDIO_SIGNAL := audio,
  !!SAMPLE_RATE  := sample_rate,
  !!N_MELS       := 128L
)

# Plot: reads only df and the constants above
audio       <- df[[AUDIO_SIGNAL]]
sample_rate <- df[[SAMPLE_RATE]][1]
n_mels      <- df[[N_MELS]][1]
n_samples   <- length(audio)

# Hann-windowed power spectrogram
n_fft_half <- N_FFT %/% 2L + 1L
hann_win   <- 0.5 * (1 - cos(2 * pi * seq(0L, N_FFT - 1L) / (N_FFT - 1L)))
n_frames   <- floor((n_samples - N_FFT) / HOP_LENGTH) + 1L
stft_power <- matrix(0.0, nrow = n_fft_half, ncol = n_frames)
for (i in seq_len(n_frames)) {
  s <- (i - 1L) * HOP_LENGTH + 1L
  stft_power[, i] <- Mod(fft(audio[s:(s + N_FFT - 1L)] * hann_win)[seq_len(n_fft_half)])^2
}

# Triangular mel filterbank
f_max     <- as.numeric(sample_rate) / 2.0
mel_pts   <- seq(hz_to_mel(F_MIN), hz_to_mel(f_max), length.out = n_mels + 2L)
hz_pts    <- mel_to_hz(mel_pts)
fft_freqs <- seq(0, f_max, length.out = n_fft_half)
mel_fb    <- matrix(0.0, nrow = n_mels, ncol = n_fft_half)
for (m in seq_len(n_mels)) {
  rising  <- (fft_freqs - hz_pts[m])      / (hz_pts[m + 1L] - hz_pts[m])
  falling <- (hz_pts[m + 2L] - fft_freqs) / (hz_pts[m + 2L] - hz_pts[m + 1L])
  mel_fb[m, ] <- pmax(0.0, pmin(rising, falling))
}

# Mel spectrogram in dB, normalized to 0 dB at the peak
mel_spec_db <- 10 * log10(mel_fb %*% stft_power + 1e-10)
mel_spec_db <- mel_spec_db - max(mel_spec_db)

mel_centers <- mel_to_hz(mel_pts[2:(n_mels + 1L)])
time_axis   <- ((seq_len(n_frames) - 1L) * HOP_LENGTH + N_FFT / 2L) / sample_rate
grid_idx    <- expand.grid(mel_band = seq_len(n_mels), time_idx = seq_len(n_frames))
spec <- tibble::tibble(
  !!TIME_S   := time_axis[grid_idx$time_idx],
  !!MEL_BAND := grid_idx$mel_band,
  !!POWER_DB := mel_spec_db[cbind(grid_idx$mel_band, grid_idx$time_idx)]
)

# Y-axis: Hz labels at the mel bands nearest the key frequencies
key_bands  <- sapply(KEY_FREQS, function(f) which.min(abs(mel_centers - f)))
key_labels <- ifelse(KEY_FREQS >= 1000, paste0(KEY_FREQS / 1000, "k Hz"), paste0(KEY_FREQS, " Hz"))

# Note onsets: frames where the upper-band energy jumps, the signature of each onset burst
upper_db     <- colMeans(mel_spec_db[(n_mels %/% 2L):n_mels, , drop = FALSE])
flux         <- c(0, diff(upper_db))
onset_frames <- which(flux > 0.5 * max(flux) & flux >= c(flux[-1], 0) & flux >= c(0, flux[-n_frames]))
onset_times  <- time_axis[onset_frames]

# Annotation positions derived from the spectrogram's own extent
band_split <- which.min(abs(mel_centers - SPLIT_FREQ))
band_2k    <- which.min(abs(mel_centers - 2 * SPLIT_FREQ))
t_range    <- range(time_axis)
x_label    <- t_range[1] + 0.03 * diff(t_range)
x_right    <- t_range[2] - 0.03 * diff(t_range)

title_str <- "spectrogram-mel · r · ggplot2 · anyplot.ai"

p <- ggplot(spec, aes(x = .data[[TIME_S]], y = .data[[MEL_BAND]], fill = .data[[POWER_DB]])) +
  geom_tile() +
  geom_vline(
    xintercept = onset_times,
    color      = INK_MUTED,
    linewidth  = 0.3,
    linetype   = "dotted"
  ) +
  geom_hline(
    yintercept = band_split,
    color      = INK_SOFT,
    linewidth  = 0.45,
    linetype   = "dashed"
  ) +
  annotate("text",
    x = x_right, y = band_split + 0.03 * n_mels,
    label = paste0(SPLIT_FREQ / 1000, " kHz"), color = INK,
    size = 3, hjust = 1
  ) +
  annotate("text",
    x = x_label, y = 0.04 * n_mels,
    label = "Fundamentals", color = INK,
    size = 3, hjust = 0, fontface = "italic"
  ) +
  annotate("text",
    x = x_label, y = band_2k + 0.03 * n_mels,
    label = "Overtones", color = INK,
    size = 3, hjust = 0, fontface = "italic"
  ) +
  scale_fill_gradientn(
    colours = SEQ_FIELDS$colours,
    values  = SEQ_FIELDS$values,
    limits  = c(-DB_RANGE, 0),
    oob     = scales::squish,
    breaks  = seq(0, -DB_RANGE, by = -20)
  ) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(breaks = key_bands, labels = key_labels, expand = c(0, 0)) +
  guides(fill = guide_colorbar(barheight = 7, barwidth = 0.7, ticks = TRUE)) +
  labs(
    title    = title_str,
    subtitle = "C-major arpeggio · 8 harmonics · mel scale compresses perceptual distances",
    x        = TIME_S,
    y        = MEL_BAND,
    fill     = POWER_DB
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.4),
    plot.title        = element_text(color = INK,        size = 12, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT,   size = 8),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 10),
    plot.margin       = margin(16, 16, 16, 16)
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
