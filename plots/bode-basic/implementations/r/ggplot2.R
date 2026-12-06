#' anyplot.ai
#' bode-basic: Bode Plot for Frequency Response
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)
GRID_MINOR  <- alpha(INK, 0.05)

IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
FREQUENCY <- "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE <- "Magnitude (dB)"  # role: magnitude_db
PHASE     <- "Phase (°)"       # role: phase_deg

# Data: replace this block with your own table, for example df <- read.csv("response.csv", check.names = FALSE)
# Transfer function G(s) = K / ((s^2/wn^2 + 2*zeta*s/wn + 1)(s/p + 1)):
# an underdamped pole pair (resonance near wn) plus one real pole
freq_hz <- 10^seq(log10(0.005), log10(50), length.out = 500)
omega   <- 2 * pi * freq_hz
gain_k  <- 1.2   # DC gain
wn      <- 2     # natural frequency of the pole pair (rad/s)
zeta    <- 0.25  # damping ratio of the pole pair
pole_p  <- 10    # real pole (rad/s)
re_den  <- 1 - (omega / wn)^2
im_den  <- 2 * zeta * omega / wn
df <- tibble::tibble(
  !!FREQUENCY := freq_hz,
  !!MAGNITUDE := 20 * log10(gain_k / (sqrt(re_den^2 + im_den^2) * sqrt(1 + (omega / pole_p)^2))),
  !!PHASE     := -(atan2(im_den, re_den) + atan(omega / pole_p)) * (180 / pi)
)

# Plot: reads only df and the constants above
freq  <- df[[FREQUENCY]]
mag   <- df[[MAGNITUDE]]
phase <- df[[PHASE]]

# Gain crossover: magnitude crosses 0 dB downward; phase margin is read there
gc_idx    <- which(diff(sign(mag)) < 0)[1]
gc_freq   <- 10^(log10(freq[gc_idx]) +
                 (0 - mag[gc_idx]) * (log10(freq[gc_idx + 1]) - log10(freq[gc_idx])) /
                 (mag[gc_idx + 1] - mag[gc_idx]))
gc_phase  <- approx(freq, phase, xout = gc_freq)$y
phase_margin <- 180 + gc_phase

# Phase crossover: phase crosses -180° downward; gain margin is read there
pc_idx    <- which(diff(sign(phase + 180)) < 0)[1]
pc_freq   <- 10^(log10(freq[pc_idx]) +
                 (-180 - phase[pc_idx]) * (log10(freq[pc_idx + 1]) - log10(freq[pc_idx])) /
                 (phase[pc_idx + 1] - phase[pc_idx]))
pc_mag    <- approx(freq, mag, xout = pc_freq)$y
gain_margin <- -pc_mag

panels <- c(MAGNITUDE, PHASE)
long_df <- tibble::tibble(
  freq  = rep(freq, 2),
  value = c(mag, phase),
  panel = factor(rep(panels, each = length(mag)), levels = panels)
)

# Reference lines: 0 dB (magnitude panel) and -180° (phase panel)
ref_df <- tibble::tibble(panel = factor(panels, levels = panels), yint = c(0, -180))

# Margin markers: gain margin at the phase crossover (curve down to 0 dB),
# phase margin at the gain crossover (curve down to -180°)
margin_df <- tibble::tibble(
  panel = factor(panels, levels = panels),
  x     = c(pc_freq, gc_freq),
  y     = c(pc_mag, gc_phase),
  yend  = c(0, -180)
)

ann_df <- tibble::tibble(
  freq  = c(pc_freq * 0.5, gc_freq * 2.5),
  value = c(pc_mag - 0.2 * diff(range(mag)), gc_phase + 0.08 * diff(range(phase))),
  label = c(sprintf("GM = %.1f dB", gain_margin),
            sprintf("PM = %.1f°", phase_margin)),
  panel = factor(panels, levels = panels)
)

title_str  <- "bode-basic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1.0, 67 / nchar(title_str))))

p <- ggplot(long_df, aes(x = freq, y = value)) +
  geom_hline(
    data = ref_df, aes(yintercept = yint),
    color = INK_MUTED, linetype = "dashed", linewidth = 0.6
  ) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.0) +
  geom_segment(
    data = margin_df, aes(x = x, xend = x, y = y, yend = yend),
    color = IMPRINT_PALETTE[5], linewidth = 0.9
  ) +
  geom_label(
    data = ann_df,
    aes(x = freq, y = value, label = label),
    color = INK, fill = ELEVATED_BG,
    linewidth = 0.25, border.colour = INK_SOFT, size = 3.5,
    label.r = unit(0.15, "lines")
  ) +
  scale_x_log10(
    breaks       = 10^(-2:1),
    labels       = c("0.01", "0.1", "1", "10"),
    minor_breaks = as.vector(outer(1:9, 10^(-3:2)))
  ) +
  facet_wrap(~ panel, ncol = 1, scales = "free_y") +
  labs(title = title_str, x = FREQUENCY, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major = element_line(color = GRID,       linewidth = 0.3),
    panel.grid.minor = element_line(color = GRID_MINOR, linewidth = 0.2),
    panel.border     = element_blank(),
    axis.line        = element_line(color = INK_SOFT,   linewidth = 0.4),
    axis.title.x     = element_text(color = INK,        size = 10),
    axis.text        = element_text(color = INK_SOFT,   size = 9),
    plot.title       = element_text(color = INK,        size = title_size, face = "bold"),
    strip.text       = element_text(color = INK,        size = 10, face = "bold"),
    strip.background = element_rect(fill = ELEVATED_BG, color = NA, linewidth = 0),
    plot.margin      = margin(10, 15, 10, 10, unit = "pt")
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
