#' anyplot.ai
#' scatter-constellation-diagram: Digital Modulation Constellation Diagram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-18

library(ggplot2)
library(ragg)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green — received symbols
  "#C475FD",  # 2 lavender
  "#4467A3",  # 3 blue
  "#BD8233",  # 4 ochre
  "#AE3030",  # 5 matte red — ideal constellation reference points
  "#2ABCCD",  # 6 cyan
  "#954477",  # 7 rose
  "#99B314"   # 8 lime
)

# Columns: set these to your table's column names
I_COMP       <- "i"        # role: i
Q_COMP       <- "q"        # role: q
IDEAL_I_COMP <- "ideal_i"  # role: ideal_i
IDEAL_Q_COMP <- "ideal_q"  # role: ideal_q

# Constants
N_PER_POINT <- 100          # received symbols per ideal point (1600 in total)
SIGMA       <- sqrt(0.05)   # SNR ~20 dB: noise power = mean signal power (10) / 100, per component

# Data: replace this block with your own table, for example df <- read.csv("symbols.csv", check.names = FALSE)
# 16-QAM: 16 ideal symbol positions on a 4x4 grid at +/-1, +/-3
set.seed(42)
ideal_grid <- expand.grid(ideal_i = c(-3, -1, 1, 3), ideal_q = c(-3, -1, 1, 3))
df <- do.call(rbind, lapply(seq_len(nrow(ideal_grid)), function(idx) {
  tibble::tibble(
    !!I_COMP       := ideal_grid$ideal_i[idx] + rnorm(N_PER_POINT, 0, SIGMA),
    !!Q_COMP       := ideal_grid$ideal_q[idx] + rnorm(N_PER_POINT, 0, SIGMA),
    !!IDEAL_I_COMP := ideal_grid$ideal_i[idx],
    !!IDEAL_Q_COMP := ideal_grid$ideal_q[idx]
  )
}))

# Plot: reads only df and the constants above
ideal_pts <- unique(df[, c(IDEAL_I_COMP, IDEAL_Q_COMP)])

# EVM: rms error vector magnitude / rms ideal signal amplitude × 100%
error_rms  <- sqrt(mean((df[[I_COMP]] - df[[IDEAL_I_COMP]])^2 +
                        (df[[Q_COMP]] - df[[IDEAL_Q_COMP]])^2, na.rm = TRUE))
signal_rms <- sqrt(mean(ideal_pts[[IDEAL_I_COMP]]^2 + ideal_pts[[IDEAL_Q_COMP]]^2))
evm_label  <- sprintf("EVM = %.1f%%", error_rms / signal_rms * 100)

# Decision boundaries fall midway between neighbouring symbol rows and columns
levels_i   <- sort(unique(df[[IDEAL_I_COMP]]))
levels_q   <- sort(unique(df[[IDEAL_Q_COMP]]))
bound_i    <- head(levels_i, -1) + diff(levels_i) / 2
bound_q    <- head(levels_q, -1) + diff(levels_q) / 2
lim        <- max(abs(c(levels_i, levels_q))) * 1.5
axis_lim   <- c(-lim, lim)

# Title character count: ~56 < 67 baseline → default title size of 12pt
plot_title <- "scatter-constellation-diagram · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  # Dashed decision-region boundaries
  geom_vline(xintercept = bound_i,
             linetype = "dashed", color = INK_SOFT, linewidth = 0.45, alpha = 0.65) +
  geom_hline(yintercept = bound_q,
             linetype = "dashed", color = INK_SOFT, linewidth = 0.45, alpha = 0.65) +
  # Received symbols — semi-transparent to reveal density clusters
  geom_point(data = df, aes(x = .data[[I_COMP]], y = .data[[Q_COMP]], color = "Received Symbols"),
             size = 0.9, alpha = 0.30, shape = 16) +
  # Ideal constellation points — prominent cross markers (engineering convention)
  geom_point(data = ideal_pts,
             aes(x = .data[[IDEAL_I_COMP]], y = .data[[IDEAL_Q_COMP]], color = "Ideal Points"),
             size = 4.5, shape = 3, stroke = 2.0) +
  # EVM annotation (bottom-right corner)
  annotate("text",
           x = lim * 0.944, y = -lim * 0.911,
           label = evm_label,
           color = INK_SOFT, size = 4.0, hjust = 1) +
  scale_color_manual(
    values = c("Received Symbols" = IMPRINT_PALETTE[1],
               "Ideal Points"     = IMPRINT_PALETTE[5]),
    breaks = c("Received Symbols", "Ideal Points"),
    name   = NULL
  ) +
  guides(color = guide_legend(
    override.aes = list(
      shape  = c(16, 3),
      size   = c(2.5, 3.5),
      alpha  = c(0.8, 1.0),
      stroke = c(0.0, 1.5)
    )
  )) +
  scale_x_continuous(limits = axis_lim, breaks = levels_i) +
  scale_y_continuous(limits = axis_lim, breaks = levels_q) +
  coord_fixed() +
  labs(
    title = plot_title,
    x     = "In-Phase (I)",
    y     = "Quadrature (Q)"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_blank(),
    panel.grid.minor  = element_blank(),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5),
    axis.ticks        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, hjust = 0),
    plot.margin       = margin(14, 18, 14, 14, "pt"),
    legend.background = element_rect(fill = NA, color = NA),
    legend.key        = element_rect(fill = NA, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_blank(),
    legend.position   = "bottom"
  )

# --- Save ---
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
