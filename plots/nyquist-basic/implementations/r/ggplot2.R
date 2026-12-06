#' anyplot.ai
#' nyquist-basic: Nyquist Plot for Control Systems
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-17

library(ggplot2)
library(ragg)
library(grid)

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

# Constants
CRITICAL_RE <- -1     # critical point (-1, 0) of the Nyquist criterion
VIEW_MIN    <- -3     # square plot window on the complex plane
VIEW_MAX    <- 1.5
LABEL_RISE  <- 0.2    # height of the critical point's label above the real axis

# Columns: set these to your table's column names
FREQUENCY <- "Frequency (rad/s)"  # role: frequency
REAL      <- "Real"               # role: real
IMAGINARY <- "Imaginary"          # role: imaginary

# Data: replace this block with your own table, for example df <- read.csv("response.csv", check.names = FALSE)
# Open-loop transfer function G(s) = 2 / (s*(s+1)*(s+2)), 800 log-spaced frequencies
omega <- exp(seq(log(0.05), log(100), length.out = 800))
s     <- 1i * omega
Gjw   <- 2 / (s * (s + 1) * (s + 2))
df <- tibble::tibble(
  !!FREQUENCY := omega,
  !!REAL      := Re(Gjw),
  !!IMAGINARY := Im(Gjw)
)

# Plot: reads only df and the constants above
re_vals <- df[[REAL]]
im_vals <- df[[IMAGINARY]]
n_pts   <- nrow(df)

# Unit circle (reference: gain = 1 boundary)
theta       <- seq(0, 2 * pi, length.out = 300)
unit_circle <- data.frame(x = cos(theta), y = sin(theta))

# Frequency annotation points: phase crossover (pc) is where the curve crosses the real axis
label_omegas <- c(0.3, 0.7, 1.0, sqrt(2), 2.5)
label_idx    <- sapply(label_omegas, function(w) which.min(abs(df[[FREQUENCY]] - w)))
label_df     <- data.frame(
  x     = re_vals[label_idx],
  y     = im_vals[label_idx],
  label = c("ω=0.3", "ω=0.7", "ω=1.0", "ω=√2 (pc)", "ω=2.5"),
  nx    = c(-0.32,   -0.32,    0.10,    -0.28,         0.20),
  ny    = c( 0.00,    0.05,   -0.18,     0.20,          0.16)
)

# Directional arrows showing the direction of increasing frequency
arrow_start <- round(c(0.231, 0.319, 0.413, 0.519, 0.644) * n_pts)
arrow_end   <- arrow_start + round(0.0275 * n_pts)
arrow_df    <- data.frame(
  x    = re_vals[arrow_start],
  y    = im_vals[arrow_start],
  xend = re_vals[arrow_end],
  yend = im_vals[arrow_end]
)
# Keep only arrows within the display window
inside   <- function(v) v > VIEW_MIN & v < VIEW_MAX
arrow_df <- arrow_df[inside(arrow_df$x) & inside(arrow_df$y) &
                     inside(arrow_df$xend) & inside(arrow_df$yend), ]

p <- ggplot() +
  # Unit circle: gain = 1 reference
  geom_path(
    data = unit_circle, aes(x = x, y = y),
    color = INK_MUTED, linewidth = 0.55, linetype = "dashed"
  ) +
  # Reference axes through origin
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.35) +
  # Nyquist curve (brand green — first series)
  geom_path(
    data = df, aes(x = .data[[REAL]], y = .data[[IMAGINARY]]),
    color = IMPRINT_PALETTE[1], linewidth = 1.15
  ) +
  # Directional arrows showing increasing frequency
  geom_segment(
    data  = arrow_df,
    aes(x = x, y = y, xend = xend, yend = yend),
    color = IMPRINT_PALETTE[1], linewidth = 1.15,
    arrow = arrow(length = unit(0.22, "cm"), type = "closed", angle = 22)
  ) +
  # Frequency annotation dots (blue)
  geom_point(
    data = label_df, aes(x = x, y = y),
    color = IMPRINT_PALETTE[3], size = 2.5, shape = 19
  ) +
  geom_text(
    data = label_df, aes(x = x, y = y, label = label),
    color = INK_SOFT, size = 2.7, nudge_x = label_df$nx, nudge_y = label_df$ny
  ) +
  # Critical point (-1, 0): matte red X (semantic anchor for the instability boundary)
  annotate(
    "point", x = CRITICAL_RE, y = 0,
    color = IMPRINT_PALETTE[5], size = 6, shape = 4, stroke = 2.8
  ) +
  annotate(
    "text", x = CRITICAL_RE - 0.12, y = LABEL_RISE, label = "(-1, 0)",
    color = IMPRINT_PALETTE[5], size = 3.0, hjust = 1
  ) +
  labs(x = REAL, y = IMAGINARY, title = "nyquist-basic · r · ggplot2 · anyplot.ai") +
  # 1:1 aspect ratio so the unit circle appears circular
  coord_fixed(ratio = 1, xlim = c(VIEW_MIN, VIEW_MAX), ylim = c(VIEW_MIN, VIEW_MAX)) +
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

# Save — square canvas (2400 × 2400 px: width=6, height=6 in, dpi=400)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
