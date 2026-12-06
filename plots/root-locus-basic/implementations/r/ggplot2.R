#' anyplot.ai
#' root-locus-basic: Root Locus Plot for Control Systems
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
GAIN      <- "Gain K"           # role: gain
BRANCH    <- "Locus branch"     # role: branch
REAL      <- "Real axis"        # role: real
IMAGINARY <- "Imaginary axis"   # role: imaginary

# Data: root locus of G(s) = K / (s(s+2)(s+4)); replace with your own table of closed-loop roots per gain
# Characteristic polynomial s^3 + 6s^2 + 8s + K = 0, swept over K and tracked branch by branch
gain_vals <- sort(unique(c(seq(0, 5, length.out = 500),
                           seq(5, 20, length.out = 300),
                           seq(20, 300, length.out = 800))))
n_branch <- 3
roots <- matrix(0 + 0i, nrow = length(gain_vals), ncol = n_branch)
prev <- sort(Re(polyroot(c(gain_vals[1], 8, 6, 1))), decreasing = TRUE) + 0i
for (i in seq_along(gain_vals)) {
  r <- polyroot(c(gain_vals[i], 8, 6, 1))
  # Nearest-neighbour matching keeps each branch continuous through the breakaway point
  best <- NULL
  best_cost <- Inf
  for (perm in list(c(1, 2, 3), c(1, 3, 2), c(2, 1, 3), c(2, 3, 1), c(3, 1, 2), c(3, 2, 1))) {
    cost <- sum(Mod(r[perm] - prev))
    if (cost < best_cost) {
      best_cost <- cost
      best <- r[perm]
    }
  }
  roots[i, ] <- best
  prev <- best
}
df <- tibble::tibble(
  !!GAIN      := rep(gain_vals, times = n_branch),
  !!BRANCH    := factor(rep(paste("Branch", seq_len(n_branch)), each = length(gain_vals))),
  !!REAL      := as.vector(Re(roots)),
  !!IMAGINARY := as.vector(Im(roots))
)

# Plot
# Derived from df: open-loop poles (K = 0), imaginary-axis crossings, direction arrows, plane limits
poles <- df |> filter(.data[[GAIN]] == min(.data[[GAIN]], na.rm = TRUE))

crossing <- bind_rows(tibble::tibble(re = numeric(), im = numeric()), unname(lapply(split(df, df[[BRANCH]]), function(b) {
  i <- which(b[[REAL]][-nrow(b)] < 0 & b[[REAL]][-1] >= 0)[1]
  if (is.na(i)) return(NULL)
  t <- -b[[REAL]][i] / (b[[REAL]][i + 1] - b[[REAL]][i])
  tibble::tibble(re = 0, im = b[[IMAGINARY]][i] + t * (b[[IMAGINARY]][i + 1] - b[[IMAGINARY]][i]))
})))

gain_max <- max(df[[GAIN]], na.rm = TRUE)
branch_levels <- unique(as.character(df[[BRANCH]]))
arrow_gain <- rep_len(c(0.07, 0.07, 0.2), length(branch_levels)) * gain_max
arrow_df <- bind_rows(lapply(seq_along(branch_levels), function(i) {
  b <- df[df[[BRANCH]] == branch_levels[i], ]
  from <- which.min(abs(b[[GAIN]] - arrow_gain[i]))
  to <- which.min(abs(b[[GAIN]] - arrow_gain[i] - 0.03 * gain_max))
  tibble::tibble(x = b[[REAL]][from], y = b[[IMAGINARY]][from], xend = b[[REAL]][to], yend = b[[IMAGINARY]][to],
                 branch = branch_levels[i])
}))

# The window frames the poles and crossings; branches run past its edge toward infinity
im_extent <- if (nrow(crossing) > 0) max(abs(crossing$im), na.rm = TRUE) else max(abs(df[[IMAGINARY]]), 1, na.rm = TRUE)
y_lim <- c(-1, 1) * (ceiling(im_extent) + 2)
x_lim <- c(floor(min(poles[[REAL]], na.rm = TRUE)) - 4, y_lim[2] * 0.4)

# Reference grid: natural frequency arcs (left half plane) and damping ratio rays
omega_max <- y_lim[2]
omega_df <- bind_rows(lapply(omega_max * (1:5) / 5, function(w) {
  theta <- seq(pi / 2, 3 * pi / 2, length.out = 200)
  tibble::tibble(re = w * cos(theta), im = w * sin(theta), grp = paste0("wn", w))
}))
zeta_df <- bind_rows(lapply(c(0.2, 0.4, 0.6, 0.8), function(z) {
  tibble::tibble(x = 0, y = 0, xend = -omega_max * z, yend = c(-1, 1) * omega_max * sqrt(1 - z^2))
}))

p <- ggplot(df, aes(x = .data[[REAL]], y = .data[[IMAGINARY]], color = .data[[BRANCH]], group = .data[[BRANCH]])) +
  geom_path(
    data = omega_df, aes(x = re, y = im, group = grp),
    color = INK_MUTED, linewidth = 0.3, linetype = "dashed", alpha = 0.55, inherit.aes = FALSE
  ) +
  geom_segment(
    data = zeta_df, aes(x = x, y = y, xend = xend, yend = yend),
    color = INK_MUTED, linewidth = 0.3, linetype = "dashed", alpha = 0.55, inherit.aes = FALSE
  ) +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.4) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.4) +
  geom_path(linewidth = 1.0, alpha = 0.9) +
  geom_segment(
    data = arrow_df, aes(x = x, y = y, xend = xend, yend = yend, color = branch),
    arrow = arrow(length = unit(0.22, "cm"), type = "closed"),
    linewidth = 1.2, inherit.aes = FALSE
  ) +
  geom_point(
    data = crossing, aes(x = re, y = im),
    shape = 18, size = 5, color = IMPRINT_PALETTE[5], inherit.aes = FALSE
  ) +
  geom_point(
    data = poles, aes(x = .data[[REAL]], y = .data[[IMAGINARY]]),
    shape = 4, size = 4, stroke = 1.5, color = INK, inherit.aes = FALSE
  ) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  coord_equal(xlim = x_lim, ylim = y_lim, expand = FALSE) +
  labs(
    title = "root-locus-basic · r · ggplot2 · anyplot.ai",
    x     = "Real Axis",
    y     = "Imaginary Axis",
    color = BRANCH
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG,     color = NA),
    panel.grid.major  = element_line(color = INK_MUTED,  linewidth = 0.15),
    panel.grid.minor  = element_line(color = INK_MUTED,  linewidth = 0.08),
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT,   linewidth = 0.4),
    axis.title        = element_text(color = INK,        size = 10),
    axis.text         = element_text(color = INK_SOFT,   size = 8),
    plot.title        = element_text(color = INK,        size = 12, margin = margin(b = 8)),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT,   size = 8),
    legend.title      = element_text(color = INK,        size = 9),
    legend.position   = "bottom",
    plot.margin       = margin(12, 14, 10, 10)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
