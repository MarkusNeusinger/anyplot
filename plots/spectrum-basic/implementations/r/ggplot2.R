#' anyplot.ai
#' spectrum-basic: Frequency Spectrum Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
FREQUENCY <- "Frequency (Hz)"  # role: frequency
AMPLITUDE <- "Amplitude (dB)"  # role: amplitude

# Data: replace this block with your own table, for example df <- read.csv("spectrum.csv", check.names = FALSE)
# Synthetic audio signal: a 440 Hz fundamental (concert A4) with decaying
# harmonics and a higher resonance, buried in noise; the FFT recovers them.
set.seed(42)
n  <- 4096   # FFT size (samples)
fs <- 8000   # sampling rate, Hz
t  <- (0:(n - 1)) / fs
signal <- 1.00 * sin(2 * pi * 440 * t) +
          0.55 * sin(2 * pi * 880 * t) +
          0.30 * sin(2 * pi * 1320 * t) +
          0.15 * sin(2 * pi * 2150 * t) +
          rnorm(n, mean = 0, sd = 0.05)
magnitude <- Mod(fft(signal)[1:(n / 2)]) * 2 / n
df <- tibble::tibble(
  !!FREQUENCY := (0:(n / 2 - 1)) * fs / n,
  !!AMPLITUDE := 20 * log10(magnitude + 1e-6)
) |> filter(.data[[FREQUENCY]] > 0)

# Plot: reads only df and the constants above
amp  <- df[[AMPLITUDE]]
is_local_max <- c(FALSE, amp[-c(1, length(amp))] > amp[-c(length(amp) - 1, length(amp))] &
                         amp[-c(1, length(amp))] > amp[-c(1, 2)], FALSE)
peaks <- df[is_local_max, ] |>
  slice_max(.data[[AMPLITUDE]], n = 4) |>
  arrange(.data[[FREQUENCY]]) |>
  # Labels give the frequency to the nearest 10 Hz (FFT bins are ~2 Hz wide);
  # the two middle labels lean outward so neighbouring labels stay apart.
  mutate(label = paste0(round(.data[[FREQUENCY]], -1), " Hz"),
         lean  = ifelse(row_number() == 2, 1.1, ifelse(row_number() == 3, -0.1, 0.5)))

p <- ggplot(df, aes(x = .data[[FREQUENCY]], y = .data[[AMPLITUDE]])) +
  geom_line(color = BRAND, linewidth = 0.4) +
  geom_point(data = peaks, color = BRAND, size = 2.5) +
  geom_text(
    data = peaks, aes(label = label, hjust = lean),
    color = INK, size = 3.4, vjust = -0.9
  ) +
  scale_x_log10(
    breaks = breaks_log(n = 8),
    labels = label_comma()
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.12))) +
  labs(
    x     = FREQUENCY,
    y     = AMPLITUDE,
    title = "spectrum-basic · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.border       = element_blank(),
    axis.line          = element_line(color = INK_SOFT),
    axis.ticks         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12)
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
