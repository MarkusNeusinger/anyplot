#' anyplot.ai
#' phase-diagram: Phase Diagram (State Space Plot)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Blend grid color toward the page background so it recedes behind the data
# (more so in dark theme, where a flat INK grid reads too bright).
mix_color <- function(c1, c2, weight) {
  rgb_mix <- col2rgb(c1) * weight + col2rgb(c2) * (1 - weight)
  rgb(rgb_mix[1], rgb_mix[2], rgb_mix[3], maxColorValue = 255)
}
GRID_COLOR <- mix_color(INK, PAGE_BG, if (THEME == "light") 0.35 else 0.22)

# Columns: set these to your table's column names
X       <- "Displacement x"  # role: x
DX_DT   <- "Velocity dx/dt"  # role: dx_dt
INITIAL <- "Initial condition"  # role: extra

# Data: replace this block with your own table, for example df <- read.csv("trajectories.csv", check.names = FALSE)
# Damped harmonic oscillator: dx/dt = v ; dv/dt = -omega^2 * x - 2 * zeta * omega * v
omega   <- 1.5
zeta    <- 0.12
dt      <- 0.02
n_steps <- 800
initial_conditions <- tibble::tibble(
  x0 = c(2.5, -2.0, 1.0),
  v0 = c(0.0, 1.5, -2.2)
)
integrate_trajectory <- function(x0, v0) {
  x <- numeric(n_steps + 1)
  v <- numeric(n_steps + 1)
  x[1] <- x0
  v[1] <- v0
  for (i in seq_len(n_steps)) {
    ax <- v[i]
    av <- -omega^2 * x[i] - 2 * zeta * omega * v[i]
    x_mid <- x[i] + 0.5 * dt * ax
    v_mid <- v[i] + 0.5 * dt * av
    av_mid <- -omega^2 * x_mid - 2 * zeta * omega * v_mid
    x[i + 1] <- x[i] + dt * v_mid
    v[i + 1] <- v[i] + dt * av_mid
  }
  tibble::tibble(x = x, dx_dt = v)
}
df <- dplyr::bind_rows(lapply(seq_len(nrow(initial_conditions)), function(i) {
  x0 <- initial_conditions$x0[i]
  v0 <- initial_conditions$v0[i]
  traj <- integrate_trajectory(x0, v0)
  tibble::tibble(
    !!X       := traj$x,
    !!DX_DT   := traj$dx_dt,
    !!INITIAL := sprintf("x0 = %.1f, v0 = %.1f", x0, v0)
  )
}))

# Plot: reads only df and the constants above
df[[INITIAL]] <- factor(df[[INITIAL]], levels = unique(df[[INITIAL]]))

# Direction arrows: a few short tangent segments sampled along the early/mid
# part of each spiral (skipped near the fixed point, where segments would be
# too short to read) so a viewer can tell which way the system evolves.
make_direction_arrows <- function(traj, n_arrows = 4, step_ahead = 7) {
  n <- nrow(traj)
  idx <- unique(round(seq(0.05, 0.55, length.out = n_arrows) * n))
  idx <- idx[idx >= 1 & idx + step_ahead <= n]
  tibble::tibble(
    x    = traj[[X]][idx],
    y    = traj[[DX_DT]][idx],
    xend = traj[[X]][idx + step_ahead],
    yend = traj[[DX_DT]][idx + step_ahead],
    grp  = traj[[INITIAL]][idx]
  )
}
arrows <- bind_rows(lapply(split(df, df[[INITIAL]]), make_direction_arrows))
start_points <- df |> group_by(.data[[INITIAL]]) |> slice(1) |> ungroup()

# Square the data domain so coord_fixed's 1:1 aspect fills the square canvas
# instead of letterboxing (the raw x/y ranges aren't symmetric).
half_extent <- max(abs(df[[X]]), abs(df[[DX_DT]]), na.rm = TRUE) * 1.08

# --- Theme --------------------------------------------------------------
anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID_COLOR, linewidth = 0.25),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "bottom",
    legend.direction  = "horizontal",
    legend.title.position = "left"
  )

# --- Plot ---------------------------------------------------------------
p <- ggplot() +
  geom_hline(yintercept = 0, color = INK_SOFT, linewidth = 0.3, alpha = 0.4) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.3, alpha = 0.4) +
  geom_path(
    data = df,
    aes(x = .data[[X]], y = .data[[DX_DT]], color = .data[[INITIAL]]),
    linewidth = 0.85, alpha = 0.85, lineend = "round"
  ) +
  geom_segment(
    data = arrows,
    aes(x = x, y = y, xend = xend, yend = yend, color = grp),
    linewidth = 0.85,
    arrow = arrow(length = unit(0.2, "cm"), type = "closed", angle = 24),
    show.legend = FALSE
  ) +
  geom_point(
    data = start_points,
    aes(x = .data[[X]], y = .data[[DX_DT]], color = .data[[INITIAL]]),
    size = 3.2, shape = 21, fill = PAGE_BG, stroke = 1.2
  ) +
  geom_point(
    aes(x = 0, y = 0),
    size = 3.5, shape = 4, stroke = 1.3, color = INK
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(df[[INITIAL]]))) +
  scale_x_continuous(limits = c(-half_extent, half_extent), expand = c(0, 0)) +
  scale_y_continuous(limits = c(-half_extent, half_extent), expand = c(0, 0)) +
  coord_fixed(ratio = 1) +
  labs(
    title = "phase-diagram · r · ggplot2 · anyplot.ai",
    x = X,
    y = DX_DT,
    color = INITIAL
  ) +
  anyplot_theme

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
