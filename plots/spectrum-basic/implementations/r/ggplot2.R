#' anyplot.ai
#' spectrum-basic: Frequency Spectrum Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-26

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
FREQUENCY <- "Frequency (Hz)"             # role: frequency
AMPLITUDE <- "Sound level (dB re 20 µPa)"  # role: amplitude

# Data: replace this block with your own table, for example df <- read.csv("spectrum.csv", check.names = FALSE)
# An invented voice singing "ah": harmonics every 120 Hz whose heights follow
# three vocal-tract resonances (humps near 730, 1,090 and 2,440 Hz) over a noise floor.
set.seed(42)
freq    <- seq(0, 4000, by = 2)   # 2,001 bins of 2 Hz
f0      <- 120                    # fundamental, Hz
harmonics <- seq(f0, max(freq), by = f0)
hump    <- function(f, centre, width) exp(-0.5 * ((f - centre) / width)^2)
level   <- 24 + 41 * hump(harmonics, 730, 130) + 39 * hump(harmonics, 1090, 150) +
           28 * hump(harmonics, 2440, 220) + 20 * hump(harmonics, f0, 80)
power   <- 10^(18.5 / 10) * rexp(length(freq))
for (i in seq_along(harmonics)) {
  power <- power + 10^(level[i] / 10) * hump(freq, harmonics[i], 2.5)
}
df <- tibble::tibble(
  !!FREQUENCY := freq,
  !!AMPLITUDE := 10 * log10(power)
)

# Plot: reads only df and the constants above
f_bin <- df[[FREQUENCY]]
amp   <- df[[AMPLITUDE]]
n     <- length(amp)
is_local_max <- c(FALSE, amp[2:(n - 1)] > amp[1:(n - 2)] & amp[2:(n - 1)] > amp[3:n], FALSE)
cand  <- df[which(is_local_max & !is.na(f_bin) & amp > median(amp, na.rm = TRUE) + 15), ] |> arrange(desc(.data[[AMPLITUDE]]))
# One label per peak: the strongest of each hump (three at most) and the lowest harmonic,
# keeping labels at least 6 % of the frequency range apart.
gap   <- 0.06 * diff(range(f_bin, na.rm = TRUE))
picked <- numeric(0)
for (f in cand[[FREQUENCY]]) {
  if (length(picked) < 3 && all(abs(f - picked) >= gap)) picked <- c(picked, f)
}
lowest <- min(cand[[FREQUENCY]])
if (all(abs(lowest - picked) >= gap)) picked <- c(picked, lowest)
peaks <- cand |>
  filter(.data[[FREQUENCY]] %in% picked) |>
  mutate(label = paste0(label_comma()(.data[[FREQUENCY]]), " Hz"))

p <- ggplot(df, aes(x = .data[[FREQUENCY]], y = .data[[AMPLITUDE]])) +
  geom_line(color = BRAND, linewidth = 0.4) +
  geom_point(data = peaks, color = BRAND, size = 2.5) +
  geom_text(
    data = peaks, aes(label = label),
    color = INK, size = 3.4, vjust = -0.9
  ) +
  scale_x_continuous(
    breaks = breaks_width(500),
    labels = label_comma(),
    expand = expansion(mult = c(0.02, 0.02))
  ) +
  scale_y_continuous(expand = expansion(mult = c(0.05, 0.12))) +
  labs(
    x     = FREQUENCY,
    y     = AMPLITUDE,
    title = "Sung Vowel Ah · spectrum-basic · r · ggplot2 · anyplot.ai"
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
