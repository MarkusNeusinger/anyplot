#' anyplot.ai
#' nyquist-basic: Nyquist Plot for Control Systems
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-17

library(ggplot2)
library(ragg)

# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)

# Imprint palette — brand green always first
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 — brand green (first series)
  "#C475FD",  # 2 — lavender
  "#4467A3",  # 3 — blue
  "#BD8233",  # 4 — ochre
  "#AE3030",  # 5 — matte red (semantic anchor: critical/error)
  "#2ABCCD",  # 6 — cyan
  "#954477",  # 7 — rose
  "#99B314"   # 8 — lime
)

# Columns: set these to your table's column names
REAL      <- "Real"       # role: real
IMAGINARY <- "Imaginary"  # role: imaginary
FREQUENCY <- "Frequency"  # role: frequency

# Data: open-loop transfer function G(s) = 2 / (s*(s+1)*(s+2)), 800 log-spaced
# frequencies; replace this block with your own table, for example
# df <- read.csv("response.csv", check.names = FALSE)
set.seed(42)
omega <- exp(seq(log(0.05), log(100), length.out = 800))
s     <- 1i * omega
G_jw  <- 2 / (s * (s + 1) * (s + 2))
df <- tibble::tibble(
  !!REAL      := Re(G_jw),
  !!IMAGINARY := Im(G_jw),
  !!FREQUENCY := omega
)

# Plot: reads only df and the constants above
# Unit circle (gain = 1 reference)
theta       <- seq(0, 2 * pi, length.out = 300)
unit_circle <- data.frame(x = cos(theta), y = sin(theta))

# Frequency annotations: pc = phase crossover (Im = 0 at w = sqrt(2))
label_omegas <- c(0.3, 0.7, 1.0, sqrt(2), 2.5)
label_idx    <- sapply(label_omegas, function(w) which.min(abs(df[[FREQUENCY]] - w)))
label_df     <- data.frame(
  x     = df[[REAL]][label_idx],
  y     = df[[IMAGINARY]][label_idx],
  label = c("ω=0.3", "ω=0.7", "ω=1.0", "ω=√2 (pc)", "ω=2.5"),
  nx    = c(-0.34, -0.36,  0.30, -0.12,  0.32),
  ny    = c( 0.00,  0.00, -0.10,  0.22,  0.14)
)

# Direction arrows centred between the labelled points, so no arrowhead sits on a dot
arrow_omegas <- c(0.46, 0.84, 1.19, 1.88)
arrow_start  <- sapply(arrow_omegas / 1.1, function(w) which.min(abs(df[[FREQUENCY]] - w)))
arrow_end    <- sapply(arrow_omegas * 1.1, function(w) which.min(abs(df[[FREQUENCY]] - w)))
arrow_df     <- data.frame(
  x    = df[[REAL]][arrow_start],
  y    = df[[IMAGINARY]][arrow_start],
  xend = df[[REAL]][arrow_end],
  yend = df[[IMAGINARY]][arrow_end]
)

plot_title <- "nyquist-basic · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  geom_path(
    data = unit_circle, aes(x = x, y = y),
    color = INK_MUTED, linewidth = 0.55, linetype = "dashed"
  ) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  geom_path(
    data = df, aes(x = .data[[REAL]], y = .data[[IMAGINARY]]),
    color = IMPRINT_PALETTE[1], linewidth = 1.15
  ) +
  geom_segment(
    data  = arrow_df,
    aes(x = x, y = y, xend = xend, yend = yend),
    color = IMPRINT_PALETTE[1], linewidth = 1.15,
    arrow = arrow(length = unit(0.22, "cm"), type = "closed", angle = 22)
  ) +
  geom_point(
    data = label_df, aes(x = x, y = y),
    color = IMPRINT_PALETTE[3], size = 2.5, shape = 19
  ) +
  geom_text(
    data = label_df, aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 2.7, nudge_x = label_df$nx, nudge_y = label_df$ny
  ) +
  # Critical point (-1, 0): matte red X
  annotate(
    "point", x = -1, y = 0,
    color = IMPRINT_PALETTE[5], size = 6, shape = 4, stroke = 2.8
  ) +
  annotate(
    "text", x = -1.4, y = -0.25, label = "(-1, 0)",
    color = IMPRINT_PALETTE[5], size = 3.0, hjust = 0.5
  ) +
  labs(x = REAL, y = IMAGINARY, title = plot_title) +
  # 1:1 aspect ratio keeps the unit circle circular
  coord_fixed(ratio = 1, xlim = c(-3, 1.5), ylim = c(-3, 1.5)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.title       = element_text(color = INK, size = 10),
    axis.text        = element_text(color = INK_SOFT, size = 8),
    plot.title       = element_text(color = INK, size = 12),
    plot.margin      = margin(20, 20, 20, 20, unit = "pt"),
    legend.position  = "none"
  )

# Save — square canvas (2400 × 2400 px)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
